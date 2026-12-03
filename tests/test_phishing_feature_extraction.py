import pandas as pd

from data_engineering.domain_processing.phishing import process_phishing


def test_phishing_processor_derives_canonical_https_and_ip_features():
    frame = pd.DataFrame({
        "url": [
            "https://example.test/login",
            "http://192.0.2.10/account",
            "https://192.0.2.1.example.test/verify",
        ],
        "label": ["legitimate", "phishing", "phishing"],
    })

    result = process_phishing(frame).dataframe

    assert result["https_status"].tolist() == [True, False, True]
    assert result["ip_address_usage"].tolist() == [False, True, True]
    assert str(result["https_status"].dtype) == "boolean"
    assert str(result["ip_address_usage"].dtype) == "boolean"


def test_phishing_processor_marks_derived_features_unavailable_for_invalid_urls():
    frame = pd.DataFrame({"url": ["not-a-url"], "label": ["unknown"]})

    result = process_phishing(frame).dataframe

    assert pd.isna(result.loc[0, "https_status"])
    assert pd.isna(result.loc[0, "ip_address_usage"])
    assert result.loc[0, "rejection_reason"] == "invalid_http_url"
