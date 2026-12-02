import pandas as pd

from app.services.lineage_integration import build_lineage_manifest


def test_lineage_manifest_tracks_real_sources_and_content_version():
    frame = pd.DataFrame({"url": ["https://a.test"], "label": ["phishing"]})
    manifest = build_lineage_manifest(
        dataset_id="DF_000001",
        dataframe=frame,
        schema_version="1.0",
        acquired_sources=[{
            "source_id": "source-1",
            "sha256": "abc123",
            "storage_uri": "storage/raw/source-1.csv",
        }],
        processing={"steps": [{"name": "normalize"}], "deduplication": {"removed": 0}},
        merge_report={"strategy": "real_only", "real_records": 1, "synthetic_records": 0},
        quality_report={"quality_status": "validated", "overall_score": 0.98},
        warnings=[],
    )

    assert manifest["dataset_id"] == "DF_000001"
    assert manifest["version"]["record_count"] == 1
    assert manifest["version"]["content_sha256"]
    assert manifest["lineage_fingerprint"]
    assert manifest["lineage"]["sources"][0]["source_id"] == "source-1"
    assert manifest["lineage"]["events"][-1]["operation"] == "final_quality_validation"


def test_lineage_manifest_records_synthetic_batch_and_is_json_safe():
    frame = pd.DataFrame({"label": ["malicious", "benign"]})
    manifest = build_lineage_manifest(
        dataset_id="DF_000002",
        dataframe=frame,
        schema_version="1.0",
        acquired_sources=[],
        processing={"steps": [], "deduplication": {}},
        merge_report={"strategy": "synthetic_only", "real_records": 0, "synthetic_records": 2},
        quality_report={"quality_status": "validated"},
        generation={
            "generated_records": 2,
            "generation_method": "rule_based",
            "generator": "DataGenerator.GenerationEngine",
            "label_counts": {"malicious": 1, "benign": 1},
            "mocked": False,
        },
        generation_job_id=17,
    )

    assert manifest["lineage"]["sources"][0]["source_type"] == "synthetic"
    assert any(event["operation"] == "synthetic_generation" for event in manifest["lineage"]["events"])
    assert manifest["version"]["lineage_fingerprint"] == manifest["lineage_fingerprint"]
