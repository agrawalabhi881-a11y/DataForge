import json
from pathlib import Path

import pandas as pd
import pytest

from data_engineering.loaders.dataset_loader import (
    load_dataset,
    load_dataset_in_batches,
)
from data_engineering.normalization.data_normalizer import normalize_dataframe


def test_csv_loader_returns_standardized_metadata(tmp_path):
    path = tmp_path / "records.csv"
    path.write_text("id,name\n1,Alice\n2,Bob\n", encoding="utf-8")

    result = load_dataset(path)

    assert result.dataframe.shape == (2, 2)
    assert result.metadata["record_count"] == 2
    assert result.metadata["column_count"] == 2
    assert result.metadata["file_format"] == "csv"
    assert result.metadata["file_size_bytes"] == path.stat().st_size
    assert result.metadata["missing_values"] == {"id": 0, "name": 0}


def test_json_loader_supports_column_projection(tmp_path):
    path = tmp_path / "records.json"
    path.write_text(json.dumps([
        {"id": 1, "name": "Alice"},
        {"id": 2, "name": "Bob"},
    ]), encoding="utf-8")

    result = load_dataset(path, columns=["name"])

    assert result.dataframe.columns.tolist() == ["name"]
    assert result.dataframe["name"].tolist() == ["Alice", "Bob"]


def test_json_column_projection_rejects_missing_column(tmp_path):
    path = tmp_path / "records.json"
    path.write_text(json.dumps([{"id": 1}]), encoding="utf-8")

    with pytest.raises(ValueError, match="Columns not found"):
        load_dataset(path, columns=["missing"])


def test_csv_batch_loader_preserves_all_rows(tmp_path):
    path = tmp_path / "records.csv"
    path.write_text("id,value\n1,a\n2,b\n3,c\n", encoding="utf-8")

    batches = list(load_dataset_in_batches(path, batch_size=2))

    assert [len(batch) for batch in batches] == [2, 1]
    assert pd.concat(batches)["id"].tolist() == [1, 2, 3]


def test_normalizer_trims_headers_and_string_cells_without_changing_source():
    source = pd.DataFrame({
        " user_id ": [" u1 ", "u2"],
        " action ": [" login ", "  "],
        "count": [1, 2],
    })
    original = source.copy(deep=True)

    result = normalize_dataframe(source)

    assert result.dataframe.columns.tolist() == ["user_id", "action", "count"]
    assert result.dataframe.loc[0, "user_id"] == "u1"
    assert pd.isna(result.dataframe.loc[1, "action"])
    pd.testing.assert_frame_equal(source, original)
    assert result.report["raw_source_modified"] is False
    assert result.report["rows_dropped"] == 0
    assert result.report["trimmed_string_cells"]["user_id"] == 1


def test_normalizer_rejects_column_name_collisions():
    source = pd.DataFrame([["a", "b"]], columns=[" user_id", "user_id "])

    with pytest.raises(ValueError, match="duplicate columns"):
        normalize_dataframe(source)


def test_normalizer_does_not_rewrite_categorical_labels_or_infer_types():
    source = pd.DataFrame({
        "label": ["Malicious", "benign"],
        "count": [1, 2],
    })

    result = normalize_dataframe(source)

    assert result.dataframe["label"].tolist() == ["Malicious", "benign"]
    assert result.dataframe["count"].dtype == source["count"].dtype
    assert result.report["labels_rewritten"] is False
    assert result.report["type_inference_performed"] is False


def test_normalizer_rejects_empty_column_names():
    source = pd.DataFrame([["x"]], columns=["   "])

    with pytest.raises(ValueError, match="cannot be empty"):
        normalize_dataframe(source)
