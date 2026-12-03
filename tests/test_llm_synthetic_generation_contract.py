import pytest

from app.services.llm_synthetic_generation import (
    SyntheticGenerationResponseError,
    _parse_records,
)


def test_llm_payload_accepts_exact_request_label_and_required_fields():
    payload = '{"records":[{"label":"anomalous","features":{"action":"unusual_login","risk_score":0.91}}]}'

    records = _parse_records(
        payload,
        expected_count=1,
        expected_label="anomalous",
        required_features=["action", "risk_score"],
        domain="user_behavior",
    )

    assert records[0]["label"] == "anomalous"
    assert records[0]["features"]["risk_score"] == 0.91


def test_llm_payload_rejects_a_different_label_instead_of_remapping():
    payload = '{"records":[{"label":"suspicious","features":{"action":"unusual_login"}}]}'

    with pytest.raises(SyntheticGenerationResponseError, match="expected 'anomalous'"):
        _parse_records(
            payload,
            expected_count=1,
            expected_label="anomalous",
            required_features=["action"],
            domain="user_behavior",
        )


def test_llm_payload_rejects_missing_required_feature():
    payload = '{"records":[{"label":"normal","features":{"action":"login"}}]}'

    with pytest.raises(SyntheticGenerationResponseError, match="risk_score"):
        _parse_records(
            payload,
            expected_count=1,
            expected_label="normal",
            required_features=["action", "risk_score"],
            domain="user_behavior",
        )


def test_phishing_payload_requires_url_when_url_features_are_derived():
    payload = '{"records":[{"label":"phishing","features":{"domain":"example.test"}}]}'

    with pytest.raises(SyntheticGenerationResponseError, match="url"):
        _parse_records(
            payload,
            expected_count=1,
            expected_label="phishing",
            required_features=["https_status", "ip_address_usage"],
            domain="phishing",
        )


def test_phishing_payload_accepts_url_as_source_for_derived_features():
    payload = '{"records":[{"label":"phishing","features":{"url":"https://example.test/login"}}]}'

    records = _parse_records(
        payload,
        expected_count=1,
        expected_label="phishing",
        required_features=["https_status", "ip_address_usage", "url_length"],
        domain="phishing",
    )

    assert records[0]["features"]["url"].startswith("https://")
