import pandas as pd
import pytest

from data_engineering.merging.dataset_merger import merge_datasets


def test_mixed_merge_aligns_different_schemas_and_preserves_provenance():
    real = pd.DataFrame({
        "url": ["https://real.example", "https://real2.example"],
        "label": ["benign", "malicious"],
        "_dataforge_source_type": ["real", "real"],
    })
    synthetic = pd.DataFrame({
        "url": ["https://synthetic.example", "https://synthetic2.example"],
        "label": ["malicious", "benign"],
        "url_length": [25, 26],
        "_dataforge_source_type": ["synthetic", "synthetic"],
    })

    result = merge_datasets(
        real, synthetic, strategy="real_plus_synthetic", target_count=4
    )

    assert len(result.dataframe) == 4
    assert result.dataframe["_dataforge_source_type"].tolist() == [
        "real", "real", "synthetic", "synthetic"
    ]
    assert result.dataframe.columns.tolist() == [
        "url", "label", "_dataforge_source_type", "url_length"
    ]
    assert result.dataframe.loc[:1, "url_length"].isna().all()
    assert result.report["columns_missing_from_real"] == ["url_length"]
    assert result.report["columns_missing_from_synthetic"] == []
    assert result.report["real_records"] == 2
    assert result.report["synthetic_records"] == 2
    assert result.report["schema_aligned"] is True
    assert result.report["schema_differences_detected"] is True


def test_merge_does_not_mutate_input_frames():
    real = pd.DataFrame({"id": [1], "_dataforge_source_type": ["real"]})
    synthetic = pd.DataFrame({"id": [2], "_dataforge_source_type": ["synthetic"]})
    real_before = real.copy(deep=True)
    synthetic_before = synthetic.copy(deep=True)

    merge_datasets(
        real, synthetic, strategy="real_plus_synthetic", target_count=2
    )

    pd.testing.assert_frame_equal(real, real_before)
    pd.testing.assert_frame_equal(synthetic, synthetic_before)


def test_real_only_merge_allows_shortfall_but_never_adds_synthetic_rows():
    real = pd.DataFrame({
        "id": [1, 2],
        "_dataforge_source_type": ["real", "real"],
    })

    result = merge_datasets(
        real, None, strategy="real_only", target_count=5
    )

    assert len(result.dataframe) == 2
    assert result.report["real_records"] == 2
    assert result.report["synthetic_records"] == 0


def test_synthetic_only_merge_requires_exact_target_count():
    synthetic = pd.DataFrame({
        "id": [1, 2, 3],
        "_dataforge_source_type": ["synthetic"] * 3,
    })

    result = merge_datasets(
        None, synthetic, strategy="synthetic_only", target_count=3
    )

    assert len(result.dataframe) == 3
    assert result.report["real_records"] == 0
    assert result.report["synthetic_records"] == 3


def test_mixed_merge_rejects_insufficient_total_records():
    real = pd.DataFrame({"id": [1], "_dataforge_source_type": ["real"]})
    synthetic = pd.DataFrame({"id": [2], "_dataforge_source_type": ["synthetic"]})

    with pytest.raises(ValueError, match="requires exactly 3 records"):
        merge_datasets(
            real, synthetic, strategy="real_plus_synthetic", target_count=3
        )


def test_merge_rejects_wrong_source_provenance():
    real = pd.DataFrame({"id": [1], "_dataforge_source_type": ["synthetic"]})

    with pytest.raises(ValueError, match="invalid provenance"):
        merge_datasets(real, None, strategy="real_only", target_count=1)


def test_real_only_rejects_synthetic_input():
    real = pd.DataFrame({"id": [1], "_dataforge_source_type": ["real"]})
    synthetic = pd.DataFrame({"id": [2], "_dataforge_source_type": ["synthetic"]})

    with pytest.raises(ValueError, match="cannot merge synthetic"):
        merge_datasets(real, synthetic, strategy="real_only", target_count=1)


def test_merge_rejects_duplicate_columns_and_empty_inputs():
    duplicate_columns = pd.DataFrame([[1, 2]], columns=["id", "id"])
    with pytest.raises(ValueError, match="duplicate column"):
        merge_datasets(
            duplicate_columns, None, strategy="real_only", target_count=1
        )

    with pytest.raises(ValueError, match="both real and synthetic inputs are empty"):
        merge_datasets(None, None, strategy="real_only", target_count=1)
