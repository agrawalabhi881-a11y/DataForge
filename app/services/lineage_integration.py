"""Pipeline-level provenance manifest generation for persisted datasets."""
from __future__ import annotations

from typing import Any, Mapping

from data_engineering.lineage.dataset_versioning import create_dataset_version
from data_engineering.lineage.lineage_tracker import LineageTracker


def build_lineage_manifest(
    *,
    dataset_id: str,
    dataframe,
    schema_version: str | None,
    acquired_sources: list[dict[str, Any]],
    processing: Mapping[str, Any],
    merge_report: Mapping[str, Any],
    quality_report: Mapping[str, Any],
    generation: Mapping[str, Any] | None = None,
    generation_job_id: int | None = None,
    warnings: list[str] | None = None,
) -> dict[str, Any]:
    """Create a JSON-safe, content-addressed audit trail for a final dataset."""
    tracker = LineageTracker(dataset_id=dataset_id)

    for source in acquired_sources:
        source_id = str(source.get("source_id") or "").strip()
        if not source_id:
            continue
        tracker.add_source(
            source_id,
            source_version=source.get("sha256") or source.get("checksum"),
            raw_reference=source.get("storage_uri") or source.get("raw_path"),
            source_type="real",
        )

    for operation, configuration, statistics in (
        ("data_processing", {}, {
            "steps": processing.get("steps", []),
            "deduplication": processing.get("deduplication", {}),
        }),
        ("dataset_merge", {}, dict(merge_report)),
        ("final_quality_validation", {}, {
            "quality_status": quality_report.get("quality_status"),
            "overall_score": quality_report.get("overall_score"),
            "assessment_summary": quality_report.get("assessment_summary", {}),
        }),
    ):
        tracker.record(
            operation,
            configuration=configuration,
            statistics=statistics,
            warnings=warnings or [],
        )

    generation = dict(generation or {})
    if int(generation.get("generated_records") or 0) > 0:
        tracker.add_source(
            f"synthetic_batch:{generation_job_id or dataset_id}",
            source_version=None,
            raw_reference=None,
            source_type="synthetic",
        )
        tracker.record(
            "synthetic_generation",
            configuration={
                "generator": generation.get("generator"),
                "method": generation.get("generation_method"),
                "mocked": generation.get("mocked", False),
            },
            statistics={
                "generated_records": int(generation.get("generated_records") or 0),
                "label_counts": generation.get("label_counts", {}),
                "validation": generation.get("validation"),
                "privacy": generation.get("privacy"),
            },
            warnings=warnings or [],
        )

    lineage = tracker.to_dict()
    lineage_fingerprint = tracker.fingerprint()
    version = create_dataset_version(
        dataframe,
        dataset_id=dataset_id,
        version="1.0",
        schema_version=schema_version,
        processing_configuration={
            "processing_steps": processing.get("steps", []),
            "merge_strategy": merge_report.get("strategy"),
        },
        lineage_fingerprint=lineage_fingerprint,
        quality_report_reference=f"dataset:{dataset_id}:quality",
    )
    return {
        "dataset_id": dataset_id,
        "version": version.to_dict(),
        "lineage": lineage,
        "lineage_fingerprint": lineage_fingerprint,
        "content_sha256": version.content_sha256,
        "warnings": list(warnings or []),
    }
