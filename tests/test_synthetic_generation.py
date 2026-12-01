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
def test_synthetic_adapter_generates_exact_count_and_requested_labels(domain, labels):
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
    assert result["validation_report"]["is_valid"] is True
    assert result["validation_report"]["valid_records"] == 6
    assert result["privacy_report"]["total_records"] == 6
    if domain == "phishing":
        assert "url_length" in result["dataframe"].columns
        assert (result["dataframe"]["url_length"] > 0).all()
    if domain == "vulnerable_code":
        assert "code_snippet" in result["dataframe"].columns


def test_synthetic_adapter_rejects_unsupported_labels():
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
