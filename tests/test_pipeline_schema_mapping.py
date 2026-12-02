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
    assert "website" in report["unmapped_columns"]


def test_tsv_loader_uses_tab_delimiter(tmp_path):
    path = tmp_path / "sample.tsv"
    path.write_text("user_id\tactivity_type\nU1\tlogin\n", encoding="utf-8")

    result = load_dataset(path)

    assert result.dataframe.columns.tolist() == ["user_id", "activity_type"]
    assert result.dataframe.iloc[0].to_dict() == {
        "user_id": "U1",
        "activity_type": "login",
    }



def test_schema_mapping_supports_all_four_dataforge_domains():
    cases = [
        (
            "attack_logs",
            {"src_ip": ["192.0.2.1"], "dst_port": [443]},
            {"source_ip", "destination_port"},
        ),
        (
            "vulnerable_code",
            {"source_code": ["print('hello')"], "lang": ["python"]},
            {"code_snippet", "programming_language"},
        ),
        (
            "user_behavior",
            {"uid": ["u-1"], "action_type": ["login"]},
            {"user_id", "activity_type"},
        ),
    ]

    for domain, columns, expected in cases:
        mapped, report = _canonicalize_source_columns(pd.DataFrame(columns), domain)
        assert expected.issubset(set(mapped.columns))
        assert expected.issubset({item["target"] for item in report["mappings"]})


def test_schema_mapping_reports_type_compatibility():
    source = pd.DataFrame({
        "website": ["https://example.com"],
        "url_length": [19],
    })

    _, report = _canonicalize_source_columns(source, "phishing")

    compatibility = report["compatibility"]
    assert "url" in {item["field"] for item in compatibility["matched"]}
    assert "url_length" in {item["field"] for item in compatibility["matched"]}
    assert compatibility["invalid_mappings"] == []


def test_schema_mapping_preserves_ambiguous_columns_without_guessing():
    source = pd.DataFrame({
        "src_ip": ["192.0.2.1"],
        "source_address": ["192.0.2.2"],
    })

    mapped, report = _canonicalize_source_columns(source, "attack_logs")

    assert "source_ip" not in mapped.columns
    assert set(report["ambiguous"]) == {"source_address", "src_ip"}
