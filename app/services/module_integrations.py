"""Composition layer connecting LLM, data acquisition and data engineering modules."""
from __future__ import annotations

import logging
import re
import os
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

from app.core.storage import resolve_storage_path


def _merge_parsed_requirements(request, parsed) -> dict:
    """Merge LLM-extracted details without overriding explicit request controls."""
    partial = parsed.specification or parsed.partial_requirements
    if partial is None:
        return {
            "status": "unusable",
            "inferred_features": [],
            "inferred_labels": [],
            "missing_fields": list(parsed.missing_fields or []),
            "warnings": ["The requirement parser returned no usable structured result."],
        }

    inferred_features = [
        field.name for field in (partial.fields or [])
        if field.required
    ]
    inferred_labels = list(partial.labels or [])

    def merge_explicit_first(explicit, inferred):
        merged = list(explicit or [])
        seen = {str(item).casefold() for item in merged}
        for item in inferred:
            normalized = str(item).strip()
            if normalized and normalized.casefold() not in seen:
                merged.append(normalized)
                seen.add(normalized.casefold())
        return merged

    request.required_features = merge_explicit_first(
        request.required_features, inferred_features
    )
    request.required_labels = merge_explicit_first(
        request.required_labels, inferred_labels
    )

    return {
        "status": "complete" if parsed.specification is not None else "partial",
        "inferred_features": inferred_features,
        "inferred_labels": inferred_labels,
        "missing_fields": list(parsed.missing_fields or []),
        "data_preference": (
            str(partial.data_preference)
            if partial.data_preference is not None else None
        ),
        "allow_synthetic_fallback": partial.allow_synthetic_fallback,
        "warnings": [],
    }


def parse_request_requirements(request) -> dict:
    """Parse natural language once and enrich missing request features/labels.

    Domain, record count, output format, and any explicitly supplied feature or
    label values remain authoritative. Provider/configuration failures degrade
    to the original request rather than blocking dataset creation.
    """
    root = Path(__file__).resolve().parents[2] / "llm"
    if not (root / "llm_schema").is_dir():
        return {
            "status": "unavailable",
            "inferred_features": [],
            "inferred_labels": [],
            "missing_fields": [],
            "warnings": ["LLM schema package is unavailable; using request fields as submitted."],
        }
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    try:
        from llm_schema.config.loader import load_provider_settings
        from llm_schema.llm.client import MultiProviderLLMClient
        from llm_schema.llm.requirement_parser import LLMRequirementParser

        settings = load_provider_settings()
        if not settings.available_providers:
            return {
                "status": "unavailable",
                "inferred_features": [],
                "inferred_labels": [],
                "missing_fields": [],
                "warnings": ["No LLM provider is configured; using request fields as submitted."],
            }
        parsed = LLMRequirementParser(
            MultiProviderLLMClient(settings)
        ).parse(request.requirements)
        return _merge_parsed_requirements(request, parsed)
    except Exception as exc:
        logger.exception("LLM requirement parsing failed; retaining explicit request fields.")
        return {
            "status": "failed",
            "inferred_features": [],
            "inferred_labels": [],
            "missing_fields": [],
            "warnings": [
                f"LLM requirement parsing failed; explicit request fields were retained ({type(exc).__name__})."
            ],
        }


def _canonicalize_source_columns(dataframe, domain: str):
    """Apply deterministic source-to-canonical mappings without guessing collisions."""
    root = Path(__file__).resolve().parents[2] / "llm"
    if not root.is_dir():
        return dataframe, {"mappings": [], "unmapped_columns": list(dataframe.columns), "warnings": ["LLM schema package is unavailable; source columns were left unchanged."]}
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    try:
        from llm_schema.mapping import DatasetProfile, compatibility_report, deterministic_mapping
        from llm_schema.mapping.mapper import ColumnProfile
    except Exception:
        logger.exception("Could not load deterministic schema mapper.")
        return dataframe, {"mappings": [], "unmapped_columns": list(dataframe.columns), "warnings": ["Schema mapper could not be loaded; source columns were left unchanged."]}

    schema_domain = {"phishing": "phishing_urls"}.get(domain, domain)
    profile = DatasetProfile(
        path="<acquired-source-data>",
        format="dataframe",
        row_count=len(dataframe),
        columns=[
            ColumnProfile(
                name=str(column),
                data_type=str(dataframe[column].dtype),
                nullable=bool(dataframe[column].isna().any()),
            )
            for column in dataframe.columns
        ],
    )
    mapping = deterministic_mapping(profile, schema_domain)
    compatibility = compatibility_report(profile, mapping)
    renamed = dataframe.copy(deep=True)
    applied = []
    warnings = []
    for item in mapping.mappings:
        if item.source == item.target:
            continue
        if item.target in renamed.columns:
            warnings.append(
                f"Skipped mapping {item.source!r} to {item.target!r}: target column already exists."
            )
            continue
        renamed = renamed.rename(columns={item.source: item.target})
        applied.append({
            "source": item.source,
            "target": item.target,
            "method": item.method,
            "confidence": item.confidence,
        })
    if mapping.ambiguous:
        warnings.append(
            "Ambiguous source columns were not renamed: "
            + ", ".join(sorted(mapping.ambiguous))
        )
    return renamed, {
        "mappings": applied,
        "unmapped_columns": mapping.unmapped_columns,
        "ambiguous": mapping.ambiguous,
        "compatibility": {
            "matched": [item.model_dump() for item in compatibility.matched],
            "missing": compatibility.missing,
            "extra": compatibility.extra,
            "incompatible": [item.model_dump() for item in compatibility.incompatible],
            "indeterminate": [item.model_dump() for item in compatibility.indeterminate],
            "invalid_mappings": [item.model_dump() for item in compatibility.invalid_mappings],
        },
        "warnings": warnings,
    }


def create_acquisition_runtime(db=None):
    """Create one shared registry for discovery and acquisition in this request."""
    from data_acquisition.connectors.github_connector import GitHubConnector
    from data_acquisition.connectors.uci_connector import UCIConnector
    from data_acquisition.connectors.open_data_connector import OpenDataConnector
    from data_acquisition.data_discovery.search_engine import DatasetDiscoveryEngine
    from data_acquisition.metadata.source_registry import SourceRegistry
    from data_acquisition.metadata.license_checker import LicenseChecker
    from data_acquisition.services.discovery_service import DiscoveryService
    from data_acquisition.services.acquisition_service import AcquisitionService
    from data_acquisition.ingestion.raw_storage import RawStorageManager

    connectors = {
        "github": GitHubConnector(),
        "uci": UCIConnector(),
        "opendata": OpenDataConnector(base_url=os.getenv(
            "DATAFORGE_OPENDATA_API", "https://api.gsa.gov/technology/datagov/v4"
        )),
    }
    registry = SourceRegistry()

    # Restore persistent source identities before discovery.
    if db is not None:
        from app.models.data_source import DataSource

        existing_sources = (
            db.query(DataSource)
            .order_by(DataSource.id)
            .all()
        )

        for source in existing_sources:
            metadata = source.source_metadata or {}
            registry_source_id = metadata.get("registry_source_id")

            if not registry_source_id:
                continue

            registry.register_source({
                "source_id": str(registry_source_id),
                "dataset_name": source.name,
                "dataset_identifier": source.dataset_identifier,
                "dataset_id": source.dataset_identifier,
                "domain": source.domain,
                "platform": source.platform,
                "source_url": source.source_url,
                "features": metadata.get("features") or [],
                "description": metadata.get("description") or "",
                "license": source.license_info,
                "access_status": (
                    "eligible"
                    if source.license_status == "verified_open"
                    else "restricted"
                    if source.license_status == "restricted"
                    else "unknown"
                ),
                "download_url": metadata.get("download_url"),
                "data_url": metadata.get("data_url"),
                "storage_uri": metadata.get("storage_uri"),
                "checksum": metadata.get("checksum"),
                "download_status": metadata.get("download_status") or "pending",
            })
    discovery = DiscoveryService(
        discovery_engine=DatasetDiscoveryEngine(connectors=connectors),
        registry=registry,
        license_checker=LicenseChecker(strict_mode=True),
    )
    acquisition = AcquisitionService(
        registry=registry,
        raw_storage=RawStorageManager(os.getenv("DATAFORGE_STORAGE_DIR", "storage")),
        connectors=connectors,
    )
    return {"registry": registry, "discovery": discovery, "acquisition": acquisition}


def discover_sources(request, runtime):
    """Search configured public connectors and optionally crawl allowlisted request URLs."""
    domain_queries = {
        "phishing": "phishing URL",
        "phishing_urls": "phishing URL",
        "attack_logs": "cyber attack logs",
        "vulnerable_code": "vulnerable code security dataset",
        "user_behavior": "cybersecurity user behavior dataset",
    }
    search_query = domain_queries.get(
        request.domain,
        request.domain.replace("_", " "),
    )

    candidates = runtime["discovery"].search_datasets({
        "query": search_query,
        "description": request.requirements,
        "domain": request.domain,
        "record_count": request.record_count,
        "required_features": list(request.required_features),
        "labels": list(request.required_labels),
        "formats": [request.output_format],
        "require_verified_license": True,
    }, max_results_per_source=5, register_results=True)

    # Crawl only URLs explicitly supplied in the request and only when the
    # operator configured an allowlist. Unknown scraped licenses remain unverified.
    allowed_domains = [
        item.strip().lower()
        for item in os.getenv("DATAFORGE_SCRAPE_ALLOWED_DOMAINS", "").split(",")
        if item.strip()
    ]
    seed_urls = re.findall(r"https?://\S+", request.requirements or "")
    if allowed_domains and seed_urls:
        try:
            from data_acquisition.scraping.crawler import WebCrawler
            from data_acquisition.scraping.url_validator import URLValidator

            crawler = WebCrawler(
                validator=URLValidator(allowed_domains=allowed_domains),
                max_pages=5,
                max_depth=1,
            )
            for item in crawler.crawl(seed_urls, domain=request.domain):
                source_url = item.get("source_url")
                if not source_url:
                    continue
                record = {
                    "dataset_name": item.get("dataset_name") or source_url,
                    "dataset_id": source_url,
                    "domain": request.domain,
                    "platform": item.get("platform") or "WebScraper",
                    "source_url": source_url,
                    "description": item.get("description") or "",
                    "record_count": item.get("record_count"),
                    "features": item.get("features") or [],
                    "format": item.get("format"),
                    "license": item.get("license"),
                    "access_status": "unknown",
                }
                record["source_id"] = runtime["registry"].register_source(record)
                candidates.append(record)
        except Exception:
            logger.exception("Allowlisted web scraping failed; continuing with API connector results.")
    return candidates


def acquire_sources(request, candidates, runtime, record_limit=None):
    """Acquire eligible sources up to one shared record budget across all sources."""
    eligible = [
        item for item in candidates
        if item.get("access_status") == "eligible" and item.get("source_id")
    ]
    acquired, warnings = [], []
    remaining = None if record_limit is None else max(0, int(record_limit))

    for candidate in eligible[:3]:
        if remaining == 0:
            break

        candidate["acquisition_attempted"] = True
        result = runtime["acquisition"].acquire_dataset(
            dataset_id=str(candidate["source_id"]),
            connector_name=str(candidate.get("platform") or "").lower(),
            domain=request.domain,
            record_limit=remaining,
        )
        candidate["acquisition_result"] = result
        if result.get("status") == "completed" and result.get("storage_uri"):
            actual_count = result.get("record_count")
            if remaining is not None and (
                actual_count is None or int(actual_count) < 1
            ):
                warnings.append(
                    f"Acquisition from {candidate.get('dataset_name')} produced no "
                    "countable records; it was not included in the real-data budget."
                )
                continue
            acquired.append({**candidate, **result})
            if remaining is not None:
                remaining = max(0, remaining - int(actual_count))
        else:
            warnings.append(
                f"Acquisition failed for {candidate.get('dataset_name')}: "
                f"{result.get('error') or 'unknown error'}"
            )

    if not candidates:
        warnings.append("No candidates discovered from configured public connectors.")
    elif not eligible:
        warnings.append("No candidate had a recognized permissive license; no source was acquired.")
    if remaining is not None and remaining > 0 and eligible:
        warnings.append(
            f"Real-source acquisition supplied fewer than the requested {record_limit} "
            f"records ({record_limit - remaining} acquired); the strategy stage must "
            "account for the shortfall."
        )
    return acquired, warnings


def process_and_assess(request, acquired):
    """Load raw files, run explicit domain processing, deduplicate and measure quality."""
    import pandas as pd
    from data_engineering.loaders.dataset_loader import load_dataset
    from data_engineering.normalization.data_normalizer import normalize_dataframe
    from data_engineering.services.processing_service import ProcessingStep, process_dataset
    from data_engineering.services.quality_service import assess_dataset_quality
    from data_engineering.cleaning.deduplication_service import deduplicate_dataset
    from app.schemas.strategy import RealDataAssessment

    frames, source_files, warnings, normalization_reports = [], [], [], []
    for item in acquired:
        try:
            path = resolve_storage_path(str(item["storage_uri"]))
            loaded = load_dataset(path)
            normalized = normalize_dataframe(loaded.dataframe)
            frame = normalized.dataframe
            frame["_dataforge_source_id"] = str(item.get("source_id"))
            frame["_dataforge_source_platform"] = str(item.get("platform") or "")
            frame["_dataforge_dataset_id"] = str(item.get("dataset_id") or "")
            frames.append(frame)
            source_files.append({
                "source_id": item.get("source_id"),
                "platform": item.get("platform"),
                "storage_uri": str(path),
                "checksum": item.get("checksum"),
                "record_count": len(loaded.dataframe),
                "loader_metadata": loaded.metadata,
                "normalization": normalized.report,
            })
            normalization_reports.append({
                "source_id": item.get("source_id"),
                **normalized.report,
            })
        except Exception as exc:
            warnings.append(f"Could not load source {item.get('source_id')}: {exc}")

    if not frames:
        return {
            "dataframe": pd.DataFrame(),
            "assessment": RealDataAssessment(relevance=0.0),
            "quality_report": {},
            "processing": {
                "steps": [],
                "warnings": warnings,
                "normalization": normalization_reports,
            },
            "source_files": source_files,
            "warnings": warnings,
        }

    combined = pd.concat(frames, ignore_index=True, sort=False)
    combined, schema_mapping = _canonicalize_source_columns(combined, request.domain)
    warnings.extend(schema_mapping.get("warnings", []))
    steps = []
    if request.domain in {"phishing", "phishing_urls"} and "url" in combined:
        from data_engineering.domain_processing.phishing import process_phishing
        steps.append(ProcessingStep("phishing_feature_extraction", process_phishing))
    elif request.domain == "attack_logs" and "timestamp" in combined:
        from data_engineering.domain_processing.attack_logs import process_attack_logs
        steps.append(ProcessingStep("attack_log_validation", process_attack_logs))
    elif request.domain == "vulnerable_code" and "code_snippet" in combined:
        from data_engineering.domain_processing.vulnerable_code import process_vulnerable_code
        steps.append(ProcessingStep("vulnerable_code_validation", process_vulnerable_code))
    elif request.domain == "user_behavior" and {"timestamp", "user_id"}.issubset(combined.columns):
        from data_engineering.domain_processing.user_behavior import process_user_behavior
        steps.append(ProcessingStep("user_behavior_validation", process_user_behavior))
    else:
        warnings.append(f"No domain processor applied: expected canonical columns for {request.domain} were not present.")

    if request.domain in {"phishing", "phishing_urls"} and "url" in combined.columns:
        steps.append(ProcessingStep(
            "cross_source_duplicate_removal",
            deduplicate_dataset,
            parameters={"subset": ["normalized_url"]},
        ))
    else:
        steps.append(ProcessingStep(
            "cross_source_duplicate_removal",
            deduplicate_dataset,
        ))
    processed = process_dataset(combined, steps, dataset_id=f"request-{request.id}", domain=request.domain)
    frame = processed.dataframe

    label_normalization = {
        "operation": "source_aware_label_normalization",
        "mappings": [],
        "rows_normalized": 0,
    }

    # UCI dataset 967 defines 0 as phishing and 1 as legitimate.
    # Apply this mapping only to rows originating from that exact dataset.
    if (
        request.domain in {"phishing", "phishing_urls"}
        and "label" in frame.columns
        and "_dataforge_source_platform" in frame.columns
        and "_dataforge_dataset_id" in frame.columns
    ):
        uci_967_mask = (
            frame["_dataforge_source_platform"]
            .astype("string")
            .str.casefold()
            .eq("uci")
            & frame["_dataforge_dataset_id"].astype("string").eq("967")
        )

        if uci_967_mask.any():
            numeric_labels = pd.to_numeric(
                frame.loc[uci_967_mask, "label"],
                errors="coerce",
            )

            non_null_labels = frame.loc[uci_967_mask, "label"].notna()
            unsupported = set(
                numeric_labels.loc[non_null_labels].dropna().unique()
            ) - {0, 1}

            if unsupported or numeric_labels.loc[non_null_labels].isna().any():
                raise ValueError(
                    "UCI dataset 967 contains unsupported phishing labels: "
                    f"{sorted(map(str, unsupported))}"
                )

            normalized = numeric_labels.map({
                0: "phishing",
                1: "legitimate",
            })

            # The earlier generic normalization may have created this column
            # with an integer dtype. Canonical labels are strings.
            frame["normalized_label"] = frame["normalized_label"].astype("object")
            frame.loc[uci_967_mask, "normalized_label"] = normalized.astype("object")

            label_normalization = {
                "operation": "source_aware_label_normalization",
                "source": "UCI dataset 967",
                "mappings": [
                    {"original": 0, "normalized": "phishing"},
                    {"original": 1, "normalized": "legitimate"},
                ],
                "rows_normalized": int(normalized.notna().sum()),
            }

    validity_rules = {}
    if request.domain in {"phishing", "phishing_urls"} and "url" in frame:
        validity_rules["url"] = "url"
    elif request.domain == "attack_logs":
        for col, rule in {
            "timestamp": "timestamp", "source_ip": "ip", "destination_ip": "ip",
            "source_port": "port", "destination_port": "port",
        }.items():
            if col in frame:
                validity_rules[col] = rule
    elif request.domain == "vulnerable_code" and "code_snippet" in frame:
        validity_rules["code_snippet"] = "nonempty"
    elif request.domain == "user_behavior":
        if "timestamp" in frame:
            validity_rules["timestamp"] = "timestamp"
        if "user_id" in frame:
            validity_rules["user_id"] = "nonempty"

    quality = assess_dataset_quality(
        frame, dataset_id=f"request-{request.id}", domain=request.domain,
        required_columns=list(request.required_features),
        required_features=list(request.required_features),
        report_options={"validity_rules": validity_rules},
    ).report
    metrics = quality.get("metrics", {})
    # Neutral scores from unconfigured rule sets are not measured passes.
    if not validity_rules and "validity" in metrics:
        metrics["validity"]["score"] = None
    if not (metrics.get("consistency") or {}).get("checked_values") and "consistency" in metrics:
        metrics["consistency"]["score"] = None
    measured_scores = [
        item["score"] for item in metrics.values()
        if isinstance(item, dict) and item.get("score") is not None
    ]
    quality["overall_score"] = (
        round(sum(measured_scores) / len(measured_scores), 2)
        if measured_scores else None
    )
    def score(name):
        metric = metrics.get(name) or {}
        if name == "validity" and not validity_rules:
            return 0.5  # neutral for strategy selection; report remains explicitly unassessed
        if name == "consistency" and not (metric.get("checked_values") or 0):
            return 0.5  # neutral for strategy selection; report remains explicitly unassessed
        return max(0.0, min(1.0, float(metric.get("score") or 0.0) / 100.0))

    labels = {}
    label_column = (
        "normalized_label"
        if "normalized_label" in frame.columns
        else "label"
    )
    if label_column in frame.columns:
        labels = {
            str(k): int(v)
            for k, v in frame[label_column].value_counts(dropna=True).items()
        }
    relevance = [float(x.get("relevance_score") or 0) for x in acquired if x.get("relevance_score") is not None]
    assessment = RealDataAssessment(
        available_record_count=len(frame),
        available_features=[str(c) for c in frame.columns],
        label_counts=labels,
        completeness=score("completeness"),
        validity=score("validity"),
        consistency=score("consistency"),
        relevance=sum(relevance) / len(relevance) if relevance else 0.0,
    )
    warnings.extend(processed.warnings)
    warnings.extend(quality.get("warnings") or [])
    return {
        "dataframe": frame,
        "assessment": assessment,
        "quality_report": quality,
        "validity_rules": validity_rules,
        "processing": {
            "steps": processed.steps,
            "warnings": processed.warnings,
            "metadata": processed.metadata,
            "schema_mapping": schema_mapping,
            "normalization": normalization_reports,
            "deduplication": next(
                (
                    item.get("transformations", [{}])[0]
                    for item in processed.steps
                    if item.get("name") == "cross_source_duplicate_removal"
                    and item.get("transformations")
                ),
                None,
            ),
            "label_normalization": label_normalization,
        },
        "source_files": source_files,
        "warnings": warnings,
    }


def persist_source(db, request, candidate):
    from app.models.data_source import DataSource
    platform = str(candidate.get("platform") or "unknown")[:50]
    identifier = str(candidate.get("dataset_id") or candidate.get("source_id") or "")[:200]
    source = db.query(DataSource).filter(
        DataSource.platform == platform,
        DataSource.dataset_identifier == identifier,
    ).one_or_none()
    if source is None:
        source = DataSource(
            name=str(candidate.get("dataset_name") or candidate.get("name") or identifier)[:200],
            platform=platform,
            source_url=str(candidate.get("source_url") or ""),
            dataset_identifier=identifier or None,
            domain=request.domain,
            license_info=candidate.get("license"),
            license_status=(
                "verified_open" if candidate.get("access_status") == "eligible"
                else "restricted" if candidate.get("access_status") == "restricted"
                else "unverified"
            ),
            source_metadata={
                "description": candidate.get("description"),
                "relevance_score": candidate.get("relevance_score"),
                "format": candidate.get("format"),
                "features": candidate.get("features") or [],
                "registry_source_id": candidate.get("source_id"),
            },
        )
        db.add(source)
        db.flush()
    return source


def assess_output_quality(request, dataframe, validity_rules):
    """Recompute the report for the exact rows written to the final artifact."""
    from data_engineering.services.quality_service import assess_dataset_quality

    report = assess_dataset_quality(
        dataframe,
        dataset_id=f"request-{request.id}",
        domain=request.domain,
        required_columns=list(request.required_features),
        required_features=list(request.required_features),
        report_options={"validity_rules": dict(validity_rules or {})},
    ).report
    metrics = report.get("metrics", {})
    if not validity_rules and "validity" in metrics:
        metrics["validity"]["score"] = None
    if not (metrics.get("consistency") or {}).get("checked_values") and "consistency" in metrics:
        metrics["consistency"]["score"] = None
    measured_scores = [
        item["score"] for item in metrics.values()
        if isinstance(item, dict) and item.get("score") is not None
    ]
    report["overall_score"] = (
        round(sum(measured_scores) / len(measured_scores), 2)
        if measured_scores else None
    )
    return report
