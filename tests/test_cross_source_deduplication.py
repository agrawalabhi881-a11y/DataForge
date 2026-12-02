import pandas as pd
import pytest

from data_engineering.cleaning.deduplication_service import deduplicate_dataset
from data_engineering.services.processing_service import ProcessingStep, process_dataset


def test_deduplicates_identical_records_across_different_sources():
    frame = pd.DataFrame({
        "url": ["https://bad.example", "https://bad.example", "https://good.example"],
        "label": ["malicious", "malicious", "benign"],
        "_dataforge_source_id": ["source-a", "source-b", "source-a"],
        "_dataforge_source_platform": ["github", "uci", "github"],
    })
    original = frame.copy(deep=True)

    result = deduplicate_dataset(frame)

    assert len(result.dataframe) == 2
    assert result.report["duplicate_records"] == 1
    assert result.report["removed_record_count"] == 1
    assert result.report["provenance_columns_excluded"] == [
        "_dataforge_source_platform", "_dataforge_source_id"
    ]
    assert result.dataframe.iloc[0]["_dataforge_source_id"] == "source-a"
    pd.testing.assert_frame_equal(frame, original)


def test_deduplication_allows_explicit_identity_subset():
    frame = pd.DataFrame({
        "url": ["https://same.example", "https://same.example"],
        "label": ["benign", "malicious"],
    })

    result = deduplicate_dataset(frame, subset=["url"])

    assert len(result.dataframe) == 1
    assert result.dataframe.iloc[0]["label"] == "benign"
    assert result.report["identity_columns"] == ["url"]


def test_deduplication_preserves_distinct_rows_with_same_partial_field():
    frame = pd.DataFrame({
        "url": ["https://same.example", "https://same.example"],
        "label": ["benign", "malicious"],
        "source_ip": ["10.0.0.1", "10.0.0.2"],
    })

    result = deduplicate_dataset(frame)

    assert len(result.dataframe) == 2
    assert result.report["duplicate_records"] == 0


def test_deduplication_reports_transformations_for_pipeline_audit():
    frame = pd.DataFrame({"id": [1, 1, 2]})

    result = process_dataset(
        frame,
        [ProcessingStep("cross_source_duplicate_removal", deduplicate_dataset)],
        dataset_id="test-dataset",
    )

    assert result.dataframe["id"].tolist() == [1, 2]
    assert result.steps[0]["transformations"][0]["rows_removed"] == 1


def test_deduplication_rejects_missing_identity_columns():
    frame = pd.DataFrame({"id": [1, 1]})

    with pytest.raises(ValueError, match="Identity columns not found"):
        deduplicate_dataset(frame, subset=["missing"])


def test_deduplication_rejects_provenance_only_frames():
    frame = pd.DataFrame({
        "_dataforge_source_id": ["a", "b"],
        "_dataforge_source_platform": ["github", "uci"],
    })

    with pytest.raises(ValueError, match="No data columns"):
        deduplicate_dataset(frame)
