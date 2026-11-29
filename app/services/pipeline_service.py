from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adaptive_engine.strategy_selector import select_strategy
from app.models.dataset import Dataset
from app.models.dataset_request import DatasetRequest
from app.models.job import AcquisitionJob, GenerationJob
from app.models.lineage import DatasetLineage
from app.models.pipeline_stage import PipelineStage
from app.models.quality_report import QualityReport
from app.schemas.strategy import Requirements, SourceEligibility
from app.services import module_integrations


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
        request.status = "completed"
        db.commit()
    except Exception:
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
    root = Path("storage") / "processed"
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


def _execute(db: Session, request: DatasetRequest) -> None:
    warnings: list[str] = []
    candidates: list[dict] = []
    acquired: list[dict] = []
    source_rows: dict[str, object] = {}
    runtime = None

    # 1. Discover public datasets and register metadata in the application database.
    with tracked_stage(db, request.id, "source_discovery") as stage:
        runtime = module_integrations.create_acquisition_runtime()
        candidates = module_integrations.discover_sources(request, runtime)
        for candidate in candidates:
            source = module_integrations.persist_source(db, request, candidate)
            source_rows[str(candidate.get("source_id"))] = source
        stage.message = (
            f"Discovered {len(candidates)} candidate source(s)."
        )

    # 2. Persist actual acquisition outcomes. Failed downloads are not treated as real data.
    with tracked_stage(db, request.id, "acquisition") as stage:
        acquired, acquisition_warnings = module_integrations.acquire_sources(request, candidates, runtime)
        warnings.extend(acquisition_warnings)
        acquired_ids = {str(item.get("source_id")) for item in acquired}
        for candidate in candidates:
            if candidate.get("access_status") != "eligible":
                continue
            source = source_rows.get(str(candidate.get("source_id")))
            if source is None:
                continue
            acquired_item = next(
                (item for item in acquired if str(item.get("source_id")) == str(candidate.get("source_id"))),
                None,
            )
            db.add(AcquisitionJob(
                source_id=source.id,
                request_id=request.id,
                method="api",
                status="completed" if acquired_item else "failed",
                download_location=(acquired_item or {}).get("storage_uri"),
                error_message=None if acquired_item else "Eligible source download failed.",
                completed_at=_now(),
            ))
        stage.message = f"Acquired {len(acquired_ids)} of {sum(1 for item in candidates if item.get('access_status') == 'eligible')} license-eligible candidate(s)."

    # 3. Run the actual data-engineering loaders, domain processors, deduplication and quality checks.
    with tracked_stage(db, request.id, "data_processing") as stage:
        processed = module_integrations.process_and_assess(request, acquired)
        warnings.extend(processed["warnings"])
        assessment = processed["assessment"]
        stage.message = (
            f"Loaded {assessment.available_record_count} real record(s); "
            f"executed {len(processed['processing'].get('steps', []))} processing step(s)."
        )

    # 4. Decide strategy only after actual acquisition and measured quality.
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
            ),
            assessment,
            eligible_sources,
        )
        request.strategy = decision.strategy
        warnings.extend(decision.warnings)
        stage.message = f"{decision.strategy}: " + "; ".join(decision.reasons)[:350]

    # 5. Synthetic generation intentionally remains a visible mock until the ML module arrives.
    plan = decision.generation_plan
    generate_count = plan.records_to_generate if plan else 0
    if generate_count > 0:
        with tracked_stage(db, request.id, "generation") as stage:
            generation_job = GenerationJob(
                request_id=request.id,
                method="rule_based",
                requested_count=generate_count,
                generated_count=0,
                status="pending",
                config={
                    **plan.model_dump(),
                    "mocked": True,
                    "note": "Synthetic generator not connected yet; no synthetic records were produced.",
                },
            )
            db.add(generation_job)
            warnings.append(
                f"Synthetic generation is still mocked: {generate_count} record(s) planned, 0 generated."
            )
            stage.message = (
                f"Mock placeholder only: {generate_count} record(s) planned; "
                "no synthetic records generated."
            )

    # 6. Persist only records that really exist. Never report mock rows as generated or validated.
    with tracked_stage(db, request.id, "dataset_build") as stage:
        frame = processed["dataframe"]
        if frame is not None and not frame.empty:
            real_limit = min(len(frame), request.record_count)
            output_frame = frame.head(real_limit).copy()
        else:
            output_frame = None

        has_real = output_frame is not None and not output_frame.empty
        source_type = "real" if has_real else "synthetic"
        actual_count = len(output_frame) if has_real else 0
        report = (
            module_integrations.assess_output_quality(
                request, output_frame, processed.get("validity_rules", {})
            )
            if has_real else {}
        )
        quality_status = "pending"
        if has_real and report.get("quality_status") == "validated" and generate_count == 0:
            quality_status = "validated"
        elif has_real and report.get("quality_status") == "needs_improvement" and generate_count == 0:
            quality_status = "failed"

        dataset = Dataset(
            project_id=request.project_id,
            request_id=request.id,
            name=f"Dataset for request {request.id}",
            domain=request.domain,
            dataset_type=f"{request.domain}_dataset",
            record_count=actual_count,
            features=list(output_frame.columns) if has_real else list(request.required_features),
            storage_uri=None,
            file_format=request.output_format,
            stage="final" if decision.strategy == "real_only" and has_real else ("processed" if has_real else "raw"),
            source_type=source_type,
            quality_status=quality_status,
        )
        db.add(dataset)
        db.flush()
        dataset.dataset_code = f"DF_{dataset.id:06d}"
        dataset.storage_uri = _write_dataset(output_frame, dataset.dataset_code, request.output_format) if has_real else None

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

        db.add(QualityReport(
            dataset_id=dataset.id,
            completeness_score=_score(report, "completeness"),
            validity_score=_score(report, "validity"),
            uniqueness_score=_score(report, "uniqueness"),
            consistency_score=_score(report, "consistency"),
            class_distribution=(
                {str(k): int(v) for k, v in output_frame["label"].value_counts(dropna=True).items()}
                if has_real and "label" in output_frame else {}
            ),
            validation_results={
                "mock": False,
                "quality_report": report,
                "processing": processed["processing"],
                "source_files": processed["source_files"],
                "synthetic_generation": {
                    "mocked": True,
                    "planned_records": generate_count,
                    "generated_records": 0,
                },
            },
            warnings=warnings,
        ))
        stage.message = (
            f"Created {dataset.dataset_code}: {actual_count} actual real record(s); "
            f"synthetic generation remains mocked."
        )
