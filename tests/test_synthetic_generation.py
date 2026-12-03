from types import SimpleNamespace

import pytest

from app.services.synthetic_generation import generate_synthetic_records


@pytest.mark.parametrize(
    ("domain", "labels"),
    [
        ("phishing", ["benign", "suspicious", "malicious"]),
        ("attack_logs", ["normal", "suspicious", "malicious"]),
        ("vulnerable_code", ["vulnerable", "secure"]),
        ("user_behavior", ["normal", "suspicious", "malicious"]),
    ],
)
def test_synthetic_adapter_generates_exact_count_and_requested_labels(domain, labels, monkeypatch):
    monkeypatch.setenv("DATAFORGE_SYNTHETIC_GENERATION_METHOD", "rule_based")
    request = SimpleNamespace(
        id=41,
        domain=domain,
        required_labels=labels,
        required_features=["url_length"] if domain == "phishing" else [],
    )
    minimums = {label: 2 for label in labels}
    plan = SimpleNamespace(required_labels=labels, class_minimums=minimums)

    result = generate_synthetic_records(request, count=6, plan=plan)

    assert result["generated_count"] == 6
    assert set(result["label_counts"]) == set(labels)
    assert sum(result["label_counts"].values()) == 6
    assert set(result["dataframe"]["_dataforge_source_type"]) == {"synthetic"}
    assert set(result["dataframe"]["_dataforge_generation_method"]) == {"rule_based"}
    # Export preparation owns the public provenance column and derives it
    # from _dataforge_source_type after real/synthetic rows are merged.
    assert "dataforge_record_source" not in result["dataframe"].columns
    assert result["validation_report"]["is_valid"] is True
    assert result["validation_report"]["valid_records"] == 6
    assert result["privacy_report"]["total_records"] == 6
    if domain == "phishing":
        assert "url_length" in result["dataframe"].columns
        assert (result["dataframe"]["url_length"] > 0).all()
    if domain == "vulnerable_code":
        assert "code_snippet" in result["dataframe"].columns


def test_synthetic_adapter_rejects_unsupported_labels(monkeypatch):
    monkeypatch.setenv("DATAFORGE_SYNTHETIC_GENERATION_METHOD", "rule_based")
    request = SimpleNamespace(
        id=42,
        domain="phishing",
        required_labels=["not-a-phishing-label"],
        required_features=[],
    )
    plan = SimpleNamespace(
        required_labels=["not-a-phishing-label"],
        class_minimums={"not-a-phishing-label": 1},
    )

    with pytest.raises(ValueError, match="Unsupported label"):
        generate_synthetic_records(request, count=1, plan=plan)

def test_phishing_request_label_maps_to_malicious_generation_but_is_preserved(monkeypatch):
    monkeypatch.setenv("DATAFORGE_SYNTHETIC_GENERATION_METHOD", "rule_based")
    request = SimpleNamespace(
        id=43,
        domain="phishing",
        required_labels=["phishing"],
        required_features=["url"],
    )
    plan = SimpleNamespace(
        required_labels=["phishing"],
        class_minimums={"phishing": 3},
    )

    result = generate_synthetic_records(request, count=3, plan=plan)

    assert result["generated_count"] == 3
    assert result["label_counts"] == {"phishing": 3}
    assert set(result["dataframe"]["label"]) == {"phishing"}
    assert result["validation_report"]["is_valid"] is True
    assert result["dataframe"]["url"].str.startswith(("http://", "https://")).all()
    assert result["dataframe"]["technique"].notna().all()


def test_synthetic_adapter_accepts_explicit_domain_label_aliases(monkeypatch):
    monkeypatch.setenv("DATAFORGE_SYNTHETIC_GENERATION_METHOD", "rule_based")
    request = SimpleNamespace(
        id=44,
        domain="attack_logs",
        required_labels=["benign", "attack"],
        required_features=[],
    )
    plan = SimpleNamespace(
        required_labels=["benign", "attack"],
        class_minimums={"benign": 1, "attack": 1},
    )

    result = generate_synthetic_records(request, count=4, plan=plan)

    assert set(result["dataframe"]["label"]) == {"benign", "attack"}
    assert result["label_counts"] == {"benign": 2, "attack": 2}




def test_phishing_adapter_derives_canonical_url_features(monkeypatch):
    monkeypatch.setenv("DATAFORGE_SYNTHETIC_GENERATION_METHOD", "rule_based")
    request = SimpleNamespace(
        id=45,
        domain="phishing",
        required_labels=["legitimate", "phishing"],
        required_features=["url", "domain", "url_length", "https_status", "ip_address_usage"],
    )
    plan = SimpleNamespace(
        required_labels=["legitimate", "phishing"],
        class_minimums={"legitimate": 1, "phishing": 1},
    )

    result = generate_synthetic_records(request, count=4, plan=plan)
    frame = result["dataframe"]

    assert {"https_status", "ip_address_usage", "url_length", "domain"}.issubset(frame.columns)
    assert str(frame["https_status"].dtype) == "boolean"
    assert str(frame["ip_address_usage"].dtype) == "boolean"
    assert frame["url_length"].dtype.kind in "iu"
    assert result["generated_count"] == 4



def test_phishing_rows_recompute_all_url_feature_aliases_from_url():
    from app.services.synthetic_generation import _rows_from_records

    record = SimpleNamespace(
        metadata={
            "url": "https://192.0.2.1/login",
            "https_usage": False,
            "https_status": False,
            "ip_based_urls": False,
            "ip_address_usage": False,
            "domain_length": 1,
            "number_of_dots": 99,
            "has_ip": False,
        },
        record_id="quality-1",
        label="phishing",
        generation_method=SimpleNamespace(value="llm"),
        data_type=SimpleNamespace(value="phishing"),
    )
    rows = _rows_from_records([record], SimpleNamespace(domain="phishing"))
    row = rows[0]

    assert row["https_usage"] is True
    assert row["https_status"] is True
    assert row["https"] is True
    assert row["has_https"] is True
    assert row["ip_based_urls"] is True
    assert row["ip_address_usage"] is True
    assert row["has_ip"] is True
    assert row["domain"] == "192.0.2.1"
    assert row["domain_length"] == len("192.0.2.1")
    assert row["number_of_dots"] == 3
    assert row["dot_count"] == 3
    assert row["url_length"] == len("https://192.0.2.1/login")

def test_auto_mode_rule_based_fallback_keeps_large_phishing_batch_unique(monkeypatch):
    from app.services import llm_synthetic_generation

    monkeypatch.setenv("DATAFORGE_SYNTHETIC_GENERATION_METHOD", "auto")

    def no_provider_configured(**_kwargs):
        raise llm_synthetic_generation.NoLLMProvidersConfigured(
            "No LLM provider is configured for synthetic generation."
        )

    monkeypatch.setattr(
        llm_synthetic_generation, "generate_llm_records", no_provider_configured
    )
    labels = ["benign", "suspicious", "malicious"]
    request = SimpleNamespace(
        id=46,
        domain="phishing",
        required_labels=labels,
        required_features=["url", "domain", "url_length"],
    )
    plan = SimpleNamespace(
        required_labels=labels,
        class_minimums={"benign": 1500, "suspicious": 1500, "malicious": 1500},
    )

    result = generate_synthetic_records(request, count=5000, plan=plan)
    urls = result["dataframe"]["url"]

    assert result["generated_count"] == 5000
    assert result["generation_method"] == "rule_based"
    assert urls.nunique() == 5000
    assert set(result["label_counts"]) == set(labels)
