import pytest

from app.services.synthetic_generation import _validate_synthetic_phishing_url
from app.services.llm_synthetic_generation import (
    SyntheticGenerationResponseError,
    _normalize_phishing_url,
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


def test_llm_phishing_url_must_use_reserved_hostnames_or_documentation_ips():
    _validate_synthetic_phishing_url("https://login.example.test/account")
    _validate_synthetic_phishing_url("http://192.0.2.25/login")

    with pytest.raises(ValueError, match="non-reserved hostname"):
        _validate_synthetic_phishing_url("https://real-bank.example/login")

    with pytest.raises(ValueError, match="non-documentation IP"):
        _validate_synthetic_phishing_url("https://8.8.8.8/login")


def test_llm_phishing_url_rejects_public_ip_embedded_in_reserved_domain():
    with pytest.raises(ValueError, match="embedded a non-documentation IP"):
        _validate_synthetic_phishing_url("https://8.8.8.8.example.test/login")


@pytest.mark.parametrize(
    ("source", "expected_host"),
    [
        ("https://real-bank.example/login", "real-bank.example.example.test"),
        ("http://8.8.8.8/login", None),
        ("https://login.example.test/account", "login.example.test"),
        ("https://8.8.8.8.example.test/login", None),
    ],
)
def test_llm_phishing_urls_are_normalized_to_reserved_hosts(source, expected_host):
    from urllib.parse import urlsplit

    normalized = _normalize_phishing_url(source, "request-9:1:0")
    host = urlsplit(normalized).hostname
    if expected_host is not None:
        assert host == expected_host
    _validate_synthetic_phishing_url(normalized)


@pytest.mark.parametrize(
    "feature",
    [
        "domain",
        "domain_length",
        "url_length",
        "https",
        "has_https",
        "https_status",
        "https_usage",
        "has_ip",
        "ip_address_usage",
        "ip_based_urls",
        "dot_count",
        "number_of_dots",
    ],
)
def test_phishing_url_derived_aliases_do_not_need_to_be_returned_by_llm(feature):
    payload = (
        '{"records":[{"label":"phishing",'
        '"features":{"url":"https://login.example.test/account"}}]}'
    )

    records = _parse_records(
        payload,
        expected_count=1,
        expected_label="phishing",
        required_features=[feature],
        domain="phishing",
    )

    assert records[0]["features"]["url"] == "https://login.example.test/account"


def test_phishing_url_derived_aliases_still_require_source_url():
    payload = '{"records":[{"label":"phishing","features":{"action":"login"}}]}'

    with pytest.raises(SyntheticGenerationResponseError, match="url"):
        _parse_records(
            payload,
            expected_count=1,
            expected_label="phishing",
            required_features=["https_usage", "number_of_dots"],
            domain="phishing",
        )


def test_phishing_prompt_requests_url_not_derived_feature_values():
    from types import SimpleNamespace
    from app.services.llm_synthetic_generation import _build_prompt

    prompt = _build_prompt(
        SimpleNamespace(domain="phishing", requirements="Generate phishing URLs"),
        "phishing",
        2,
        ["url", "domain_length", "https_usage", "ip_based_urls", "number_of_dots"],
        1,
    )

    assert 'Required feature names to generate: ["url"]' in prompt
    assert '"url":' in prompt
    assert '"domain_length":' not in prompt
    assert '"https_usage":' not in prompt
    assert '"ip_based_urls":' not in prompt
    assert '"number_of_dots":' not in prompt
