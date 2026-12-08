from contextlib import contextmanager
from datetime import datetime, timezone
import inspect
from math import ceil
from pathlib import Path
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adaptive_engine.strategy_selector import select_strategy
from app.adaptive_engine.decision_config import DEFAULT_CONFIG
from app.models.dataset import Dataset
from app.models.dataset_request import DatasetRequest
from app.models.job import AcquisitionJob, GenerationJob
from app.models.lineage import DatasetLineage
from app.models.pipeline_stage import PipelineStage
from app.models.quality_report import QualityReport
from app.core.storage import storage_root
from app.schemas.strategy import Requirements, SourceEligibility
from app.services import module_integrations
from app.services.synthetic_generation import generate_synthetic_records
from app.services.lineage_integration import build_lineage_manifest
import logging

logger = logging.getLogger(__name__)

class InvalidStateError(Exception):
    """The request is not in a state that allows this action."""


def _now() -> datetime:
    return datetime.now(timezone.utc)


@contextmanager
def tracked_stage(db: Session, request_id: int, name: str):
    row = PipelineStage(
        request_id=request_id, stage=name, status="running", started_at=_now()
    )
    db.add(row)
    db.commit()
    stage_id = row.id
    try:
        yield row
    except Exception as exc:
        db.rollback()
        failed = db.get(PipelineStage, stage_id)
        failed.status = "failed"
        failed.message = str(exc)[:500]
        failed.completed_at = _now()
        db.commit()
        raise
    else:
        row.status = "completed"
        row.completed_at = _now()
        db.commit()


def list_stages(db: Session, request_id: int) -> list[PipelineStage]:
    return list(db.scalars(
        select(PipelineStage)
        .where(PipelineStage.request_id == request_id)
        .order_by(PipelineStage.id)
    ))


def run_pipeline(db: Session, request: DatasetRequest) -> DatasetRequest:
    if request.status != "pending":
        raise InvalidStateError(
            f"Only a pending request can run (this one is {request.status})"
        )
    request_id = request.id
    request.status = "processing"
    db.commit()
    try:
        _execute(db, request)
        dataset = db.scalar(
            select(Dataset)
            .where(Dataset.request_id == request_id)
            .order_by(Dataset.id.desc())
        )
        if dataset is None:
            raise RuntimeError("Pipeline finished without persisting a dataset.")
        request.status = (
            "completed" if dataset.quality_status == "validated" else "failed"
        )
        db.commit()
    except Exception:
        logger.exception("Pipeline failed for request_id=%s", request_id)
        db.rollback()
        request = db.get(DatasetRequest, request_id)
        request.status = "failed"
        db.commit()
    db.refresh(request)
    return request


def _score(report: dict, metric: str):
    value = ((report.get("metrics") or {}).get(metric) or {}).get("score")
    return None if value is None else round(float(value) / 100.0, 4)


def _write_dataset(frame, dataset_code: str, output_format: str) -> str | None:
    if frame is None or frame.empty:
        return None
    root = storage_root() / "processed"
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"{dataset_code}.{output_format}"
    if output_format == "csv":
        frame.to_csv(path, index=False)
    elif output_format in {"json", "jsonl"}:
        frame.to_json(path, orient="records", lines=(output_format == "jsonl"), date_format="iso")
    elif output_format == "parquet":
        frame.to_parquet(path, index=False)
    elif output_format == "xlsx":
        frame.to_excel(path, index=False)
    else:
        raise ValueError(f"Unsupported output format: {output_format}")
    return path.as_posix()


def _prepare_export_frame(output_frame):
    """Expose record-level provenance while removing internal pipeline columns."""
    export_frame = output_frame.copy()
    provenance_columns = {
        "_dataforge_source_type": "dataforge_record_source",
        "_dataforge_source_id": "dataforge_source_id",
        "_dataforge_source_platform": "dataforge_source_platform",
        "_dataforge_dataset_id": "dataforge_source_dataset_id",
    }
    for internal_name, export_name in provenance_columns.items():
        if internal_name in export_frame.columns:
            if export_name in export_frame.columns:
                raise ValueError(
                    f"Cannot export provenance: column '{export_name}' already exists."
                )
            export_frame[export_name] = export_frame[internal_name]

    internal_columns = [
        column for column in export_frame.columns
        if column.startswith("_dataforge_")
    ]
    return export_frame.drop(columns=internal_columns, errors="ignore")


def _execute(db: Session, request: DatasetRequest) -> None:
    warnings: list[str] = []
    candidates: list[dict] = []
    acquired: list[dict] = []
    source_rows: dict[str, object] = {}
    runtime = None

    # 1. Parse the natural-language request before source discovery. Explicit API
    # controls remain authoritative; parsed fields/labels fill or extend the lists.
    with tracked_stage(db, request.id, "requirement_parsing") as stage:
        parsing = module_integrations.parse_request_requirements(request)
        warnings.extend(parsing.get("warnings", []))
        # The Create Dataset form no longer asks users to enumerate these.
        # Use the LLM parser output as the canonical inferred requirements,
        # while preserving explicit API-supplied values when present.
        request.required_features = request.required_features or parsing.get("inferred_features", [])
        request.required_labels = request.required_labels or parsing.get("inferred_labels", [])
        db.add(request)
        db.flush()
        stage.message = (
            f"LLM parsing {parsing.get('status')}: "
            f"{len(parsing.get('inferred_features', []))} feature(s), "
            f"{len(parsing.get('inferred_labels', []))} label(s) inferred."
        )

    # 2. Discover public datasets and register metadata in the application database.
    with tracked_stage(db, request.id, "source_discovery") as stage:
        runtime_factory = module_integrations.create_acquisition_runtime
        factory_parameters = inspect.signature(runtime_factory).parameters
        accepts_database = (
            "db" in factory_parameters
            or any(
                parameter.kind == inspect.Parameter.VAR_KEYWORD
                for parameter in factory_parameters.values()
            )
        )
        runtime = runtime_factory(db) if accepts_database else runtime_factory()
        candidates = module_integrations.discover_sources(request, runtime)
        for candidate in candidates:
            source = module_integrations.persist_source(db, request, candidate)
            source_rows[str(candidate.get("source_id"))] = source
        stage.message = f"Discovered {len(candidates)} candidate source(s)."

    # 3. Bound external acquisition to the real-data share needed by the request.
    # For an explicit mixed request, reserve the configured synthetic share up front.
    explicit_preferences = {
        "real_only": "real_only",
        "synthetic_only": "synthetic_only",
        "real_plus_synthetic": "both",
    }
    # A form selection is authoritative; Adaptive leaves request.strategy unset
    # and continues to use the LLM-inferred preference / adaptive default.
    requested_preference = (
        explicit_preferences.get(request.strategy)
        or parsing.get("data_preference")
        or "real_preferred"
    )
    if requested_preference == "synthetic_only":
        real_record_limit = 0
    elif requested_preference == "both":
        synthetic_target = ceil(
            request.record_count * DEFAULT_CONFIG.mixed_synthetic_ratio
        )
        real_record_limit = max(1, request.record_count - synthetic_target)
    else:
        real_record_limit = request.record_count

    # Failed downloads and unsupported formats are never treated as real data.
    with tracked_stage(db, request.id, "acquisition") as stage:
        acquisition_function = module_integrations.acquire_sources
        acquisition_parameters = inspect.signature(acquisition_function).parameters
        accepts_record_limit = (
            "record_limit" in acquisition_parameters
            or any(
                parameter.kind == inspect.Parameter.VAR_KEYWORD
                for parameter in acquisition_parameters.values()
            )
        )
        if accepts_record_limit:
            acquired, acquisition_warnings = acquisition_function(
                request,
                candidates,
                runtime,
                record_limit=real_record_limit,
            )
        else:
            acquired, acquisition_warnings = acquisition_function(
                request,
                candidates,
                runtime,
            )
        warnings.extend(acquisition_warnings)
        acquired_ids = {str(item.get("source_id")) for item in acquired}
        for candidate in candidates:
            if not candidate.get("acquisition_attempted"):
                continue
            source = source_rows.get(str(candidate.get("source_id")))
            if source is None:
                continue
            acquisition_result = candidate.get("acquisition_result") or {}
            succeeded = (
                acquisition_result.get("status") == "completed"
                and bool(acquisition_result.get("storage_uri"))
            )
            db.add(AcquisitionJob(
                source_id=source.id,
                request_id=request.id,
                method="api",
                status="completed" if succeeded else "failed",
                download_location=acquisition_result.get("storage_uri"),
                error_message=None if succeeded else (
                    acquisition_result.get("error") or "Eligible source download failed."
                ),
                completed_at=_now(),
            ))
            if succeeded:
                metadata = dict(source.source_metadata or {})
                metadata.update({
                    "storage_uri": acquisition_result.get("storage_uri"),
                    "checksum": acquisition_result.get("checksum"),
                    "file_size_bytes": acquisition_result.get("file_size_bytes"),
                    "download_status": "completed",
                    "record_limit": acquisition_result.get("record_limit"),
                    "record_count": acquisition_result.get("record_count"),
                })
                source.source_metadata = metadata
            else:
                metadata = dict(source.source_metadata or {})
                metadata["download_status"] = "failed"
                metadata["last_acquisition_error"] = acquisition_result.get("error")
                source.source_metadata = metadata
        acquired_records = sum(int(item.get("record_count") or 0) for item in acquired)
        stage.message = (
            f"Acquired {acquired_records} real record(s) across {len(acquired_ids)} "
            f"source(s); requested acquisition cap: {real_record_limit}."
        )

    # 4. Run the actual data-engineering loaders, domain processors, deduplication and quality checks.
    with tracked_stage(db, request.id, "data_processing") as stage:
        processed = module_integrations.process_and_assess(request, acquired)
        warnings.extend(processed["warnings"])
        assessment = processed["assessment"]
        stage.message = (
            f"Loaded {assessment.available_record_count} real record(s); "
            f"executed {len(processed['processing'].get('steps', []))} processing step(s)."
        )

    # 5. Decide strategy only after actual acquisition and measured quality.
    with tracked_stage(db, request.id, "strategy_selection") as stage:
        eligible_sources = []
        for item in acquired:
            source = source_rows.get(str(item.get("source_id")))
            if source is None:
                continue
            eligible_sources.append(SourceEligibility(
                source_id=source.id,
                license_status=source.license_status,
                access_ok=True,
                acquired=True,
            ))
        decision = select_strategy(
            Requirements(
                domain=request.domain,
                record_count=request.record_count,
                required_features=request.required_features,
                required_labels=request.required_labels,
                data_preference=requested_preference,
                allow_synthetic_fallback=(
                    True
                    if request.strategy == "real_plus_synthetic"
                    else (
                        parsing.get("allow_synthetic_fallback")
                        if parsing.get("allow_synthetic_fallback") is not None
                        else True
                    )
                ),
            ),
            assessment,
            eligible_sources,
        )
        if request.strategy == "real_plus_synthetic" and decision.strategy != "real_plus_synthetic":
            raise ValueError(
                "Mixed Data was selected, but DataForge could not find eligible real data "
                "that meets the quality requirements. Check source availability and quality, "
                "or choose Adaptive or Synthetic Only."
            )
        request.strategy = decision.strategy
        warnings.extend(decision.warnings)
        stage.message = f"{decision.strategy}: " + "; ".join(decision.reasons)[:350]

    # 6. Generate actual synthetic rows using the DataGenerator package.
    plan = decision.generation_plan
    generate_count = int(plan.records_to_generate) if plan else 0
    if decision.strategy == "synthetic_only":
        generate_count = request.record_count
    elif decision.strategy == "real_plus_synthetic" and plan:
        generate_count = min(
            request.record_count,
            max(generate_count, request.record_count - int(plan.real_records_to_use)),
        )
    generated = None
    generation_job = None
    if generate_count > 0:
        with tracked_stage(db, request.id, "generation") as stage:
            generation_job = GenerationJob(
                request_id=request.id,
                method="rule_based",
                requested_count=generate_count,
                generated_count=0,
                status="running",
                config={
                    **(plan.model_dump() if plan else {}),
                    "generator": "DataGenerator.GenerationEngine",
                    "generation_method": "rule_based",
                    "mocked": False,
                },
            )
            db.add(generation_job)
            db.flush()
            try:
                generated = generate_synthetic_records(request, generate_count, plan)
            except Exception as exc:
                generation_job.status = "failed"
                generation_job.error_message = str(exc)[:2000]
                generation_job.completed_at = _now()
                db.commit()
                raise
            generation_job.generated_count = int(generated["generated_count"])
            generation_job.method = (
                "llm_based"
                if generated.get("generation_method") == "llm"
                else "rule_based"
            )
            generation_job.status = "completed"
            generation_job.config = {
                **generation_job.config,
                "generation_method": generated.get("generation_method", "rule_based"),
                "label_counts": generated["label_counts"],
                "generator": generated["generator"],
                "validation": generated["validation_report"],
                "privacy_score": generated["privacy_report"]["privacy_score"],
            }
            generation_job.completed_at = _now()
            warnings.extend(generated["warnings"])
            stage.message = (
                f"Generated and validated {generation_job.generated_count} "
                f"synthetic record(s) with {generated['generator']}."
            )

    # 7. Persist the exact real/synthetic rows and their provenance.
    with tracked_stage(db, request.id, "dataset_build") as stage:
        real_frame = processed["dataframe"]
        if real_frame is not None and not real_frame.empty:
            real_limit = request.record_count
            if decision.strategy == "synthetic_only":
                real_limit = 0
            elif decision.strategy == "real_plus_synthetic":
                real_limit = max(0, request.record_count - generate_count)
                if plan:
                    real_limit = min(real_limit, int(plan.real_records_to_use))
            real_frame = real_frame.head(real_limit).copy()

            # Phishing datasets use one canonical label schema across
            # acquired and synthetic records. Preserve the source label.
            if (
                not real_frame.empty
                and request.domain in {"phishing", "phishing_urls"}
            ):
                required_labels = {
                    str(value).strip().casefold()
                    for value in (request.required_labels or [])
                }
                if "normalized_label" not in real_frame.columns:
                    if "label" not in real_frame.columns:
                        raise ValueError(
                            "Cannot build phishing dataset: real records have "
                            "neither normalized_label nor a source label column."
                        )
                    if real_frame["label"].isna().any():
                        raise ValueError(
                            "Cannot normalize phishing labels: source records "
                            "contain missing label values."
                        )
                    source_labels = real_frame["label"].astype(str).str.strip().str.casefold()
                    observed_source_labels = set(source_labels.unique())
                    if not required_labels or not observed_source_labels.issubset(required_labels):
                        raise ValueError(
                            "Real source labels are not already in the requested "
                            "canonical label vocabulary. A source-specific label "
                            "mapping is required before mixing datasets."
                        )
                    real_frame["normalized_label"] = source_labels

                if real_frame["normalized_label"].isna().any():
                    raise ValueError(
                        "Cannot build phishing dataset: real records contain "
                        "missing normalized labels."
                    )

                if "label" not in real_frame.columns:
                    raise ValueError(
                        "Cannot preserve source labels: real records are "
                        "missing the original label column."
                    )

                if "source_label" in real_frame.columns:
                    raise ValueError(
                        "Cannot preserve source labels: source_label already "
                        "exists in the real dataset."
                    )

                canonical_labels = (
                    real_frame["normalized_label"].astype(str).str.strip().str.casefold()
                )
                observed_labels = {
                    value.casefold()
                    for value in canonical_labels.unique()
                }

                if required_labels and not observed_labels.issubset(required_labels):
                    raise ValueError(
                        "Real dataset contains canonical labels outside the "
                        f"requested label set: {sorted(observed_labels - required_labels)}"
                    )

                real_frame["source_label"] = real_frame["label"]
                real_frame["label"] = canonical_labels
                real_frame = real_frame.drop(columns=["normalized_label"])

            real_frame["_dataforge_source_type"] = "real"
        else:
            real_frame = None

        if decision.strategy == "synthetic_only":
            real_frame = None
        synthetic_frame = generated["dataframe"] if generated else None
        if decision.strategy == "real_only":
            synthetic_frame = None

        from data_engineering.merging.dataset_merger import merge_datasets

        try:
            merge_result = merge_datasets(
                real_frame,
                synthetic_frame,
                strategy=decision.strategy,
                target_count=request.record_count,
            )
        except (TypeError, ValueError) as exc:
            raise RuntimeError(f"Dataset merge failed: {exc}") from exc
        output_frame = merge_result.dataframe

        has_real = bool((output_frame.get("_dataforge_source_type") == "real").any()) if "_dataforge_source_type" in output_frame else False
        has_synthetic = bool((output_frame.get("_dataforge_source_type") == "synthetic").any()) if "_dataforge_source_type" in output_frame else False
        if has_real and has_synthetic:
            source_type = "mixed"
        elif has_synthetic:
            source_type = "synthetic"
        else:
            source_type = "real"
        actual_count = len(output_frame)

        # Keep record-level real/synthetic provenance in the user export.
        export_frame = _prepare_export_frame(output_frame)
        report = module_integrations.assess_output_quality(
            request, export_frame, processed.get("validity_rules", {})
        )
        from data_engineering.validation.final_validator import validate_final_dataset

        final_validation = validate_final_dataset(
            export_frame,
            target_count=request.record_count,
            provenance_dataframe=output_frame,
            required_features=list(request.required_features),
            required_labels=list(request.required_labels),
            quality_report=report,
        )
        report["final_validation"] = final_validation
        warnings.extend(final_validation["warnings"])
        warnings.extend(final_validation["errors"])
        quality_status = "validated" if final_validation["passed"] else "failed"
        if requested_preference == "both":
            expected_synthetic = ceil(
                request.record_count * DEFAULT_CONFIG.mixed_synthetic_ratio
            )
            expected_real = request.record_count - expected_synthetic
            actual_real = int(merge_result.report.get("real_records", 0))
            actual_synthetic = int(merge_result.report.get("synthetic_records", 0))
            if (
                actual_real != expected_real
                or actual_synthetic != expected_synthetic
            ):
                warnings.append(
                    "The requested mixed-data composition was not achieved: "
                    f"expected {expected_real} real + {expected_synthetic} synthetic "
                    f"records, got {actual_real} real + {actual_synthetic} synthetic."
                )
                if final_validation["passed"]:
                    quality_status = "needs_review"

        report["quality_status"] = quality_status
        report["warnings"] = list(dict.fromkeys(
            list(report.get("warnings") or []) + warnings
        ))

        visible_features = [
            str(column) for column in export_frame.columns
            if not str(column).startswith("_dataforge_")
        ]
        dataset = Dataset(
            project_id=request.project_id,
            request_id=request.id,
            name=f"Dataset for request {request.id}",
            domain=request.domain,
            dataset_type=f"{request.domain}_dataset",
            record_count=actual_count,
            features=visible_features,
            storage_uri=None,
            file_format=request.output_format,
            stage="synthetic" if source_type == "synthetic" else ("final" if source_type == "mixed" else "processed"),
            source_type=source_type,
            quality_status=quality_status,
        )
        db.add(dataset)
        db.flush()
        dataset.dataset_code = f"DF_{dataset.id:06d}"
        dataset.storage_uri = _write_dataset(export_frame, dataset.dataset_code, request.output_format)
        if generation_job is not None:
            generation_job.dataset_id = dataset.id

        if has_real:
            for item in acquired:
                source = source_rows.get(str(item.get("source_id")))
                if source is not None:
                    db.add(DatasetLineage(
                        dataset_id=dataset.id,
                        record_ref=f"source:{source.id}",
                        source_type="real",
                        original_source_id=source.id,
                        transformation_history=[
                            "raw_acquisition",
                            "dataset_loader",
                            *[step.get("name", "processing") for step in processed["processing"].get("steps", [])],
                        ],
                    ))

        if has_synthetic and generated:
            db.add(DatasetLineage(
                dataset_id=dataset.id,
                record_ref=f"synthetic_batch:{generation_job.id if generation_job else request.id}",
                source_type="synthetic",
                original_source_id=None,
                generation_method="rule_based",
                transformation_history=[
                    "DataGenerator.GenerationEngine",
                    "schema_adapter",
                    f"generated_records:{int(generated['generated_count'])}",
                    f"label_counts:{generated['label_counts']}",
                ],
            ))

        class_distribution = (
            {str(k): int(v) for k, v in export_frame["label"].value_counts(dropna=True).items()}
            if "label" in export_frame else {}
        )
        lineage_manifest = build_lineage_manifest(
            dataset_id=dataset.dataset_code,
            dataframe=export_frame,
            schema_version=dataset.schema_version,
            acquired_sources=acquired,
            processing=processed["processing"],
            merge_report=merge_result.report,
            quality_report=report,
            generation={
                "generated_records": int(generated["generated_count"]) if generated else 0,
                "generation_method": generated["generation_method"] if generated else None,
                "generator": generated["generator"] if generated else None,
                "label_counts": generated["label_counts"] if generated else {},
                "validation": generated["validation_report"] if generated else None,
                "privacy": generated["privacy_report"] if generated else None,
                "mocked": False,
            },
            generation_job_id=generation_job.id if generation_job else None,
            warnings=warnings,
        )
        db.add(QualityReport(
            dataset_id=dataset.id,
            completeness_score=_score(report, "completeness"),
            validity_score=_score(report, "validity"),
            uniqueness_score=_score(report, "uniqueness"),
            consistency_score=_score(report, "consistency"),
            class_distribution=class_distribution,
            validation_results={
                "mock": False,
                "lineage_manifest": lineage_manifest,
                "quality_report": report,
                "processing": processed["processing"],
                "dataset_merge": merge_result.report,
                "source_files": processed["source_files"],
                "requirement_parsing": {
                    "status": parsing.get("status"),
                    "inferred_features": parsing.get("inferred_features", []),
                    "inferred_labels": parsing.get("inferred_labels", []),
                    "missing_fields": parsing.get("missing_fields", []),
                    "data_preference": parsing.get("data_preference"),
                    "allow_synthetic_fallback": parsing.get("allow_synthetic_fallback"),
                },
                "strategy_analysis": {
                    "strategy": decision.strategy,
                    "reasons": decision.reasons,
                    "warnings": decision.warnings,
                    "metrics": decision.metrics,
                },
                "synthetic_generation": {
                    "mocked": False,
                    "planned_records": generate_count,
                    "generated_records": int(generated["generated_count"]) if generated else 0,
                    "generation_method": generated["generation_method"] if generated else None,
                    "label_counts": generated["label_counts"] if generated else {},
                    "generator": generated["generator"] if generated else None,
                    "validation": generated["validation_report"] if generated else None,
                    "privacy": generated["privacy_report"] if generated else None,
                },
            },
            warnings=warnings,
        ))
        stage.message = (
            f"Created {dataset.dataset_code}: {actual_count} persisted record(s) "
            f"({merge_result.report['real_records']} real, "
            f"{merge_result.report['synthetic_records']} synthetic). "
            f"Final quality status: {quality_status}."
        )
