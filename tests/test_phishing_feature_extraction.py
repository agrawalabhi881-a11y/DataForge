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
