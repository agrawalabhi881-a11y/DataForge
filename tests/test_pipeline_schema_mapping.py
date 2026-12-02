import pandas as pd

from app.services.module_integrations import _canonicalize_source_columns
from data_engineering.loaders.dataset_loader import load_dataset


def test_phishing_source_columns_map_to_canonical_schema():
    source = pd.DataFrame({
        "website": ["https://example.com"],
        "has_https": [True],
        "number_of_dots": [1],
    })

    mapped, report = _canonicalize_source_columns(source, "phishing")

    assert "url" in mapped.columns
    assert "https" in mapped.columns
    assert "dot_count" in mapped.columns
    assert mapped.loc[0, "url"] == "https://example.com"
    assert {item["target"] for item in report["mappings"]} >= {
        "url", "https", "dot_count"
    }


def test_schema_mapping_does_not_overwrite_existing_canonical_column():
    source = pd.DataFrame({
        "url": ["https://canonical.example"],
        "website": ["https://alias.example"],
    })

    mapped, report = _canonicalize_source_columns(source, "phishing")

    assert mapped["url"].tolist() == ["https://canonical.example"]
    assert any("already exists" in warning for warning in report["warnings"])


def test_tsv_loader_uses_tab_delimiter(tmp_path):
    path = tmp_path / "sample.tsv"
    path.write_text("user_id\tactivity_type\nU1\tlogin\n", encoding="utf-8")

    result = load_dataset(path)

    assert result.dataframe.columns.tolist() == ["user_id", "activity_type"]
    assert result.dataframe.iloc[0].to_dict() == {
        "user_id": "U1",
        "activity_type": "login",
    }
