import pandas as pd
import pytest

from data_engineering.validation.final_validator import validate_final_dataset


def _quality(score=95.0):
    return {
        "overall_score": score,
        "metrics": {
            "completeness": {"score": 100.0, "status": "assessed"},
            "validity": {"score": 90.0, "status": "assessed"},
            "consistency": {"score": None, "status": "not_assessed"},
        },
    }


def test_final_validation_passes_complete_dataset_and_discloses_unassessed_metrics():
    frame = pd.DataFrame({
        "url": ["https://a.test", "https://b.test"],
        "label": ["phishing", "benign"],
    })
    provenance = pd.DataFrame({"_dataforge_source_type": ["real", "synthetic"]})

    result = validate_final_dataset(
        frame,
        target_count=2,
        required_features=["url", "label"],
        required_labels=["phishing", "benign"],
        quality_report=_quality(),
        provenance_dataframe=provenance,
    )

    assert result["passed"] is True
    assert result["status"] == "passed"
    assert result["provenance_counts"] == {"real": 1, "synthetic": 1}
    assert result["warnings"] == ["consistency was not assessed."]
    assert result["errors"] == []


def test_final_validation_fails_record_count_features_labels_and_quality():
    frame = pd.DataFrame({
        "url": ["https://a.test"],
        "label": ["phishing"],
    })
    provenance = pd.DataFrame({"_dataforge_source_type": ["real"]})

    result = validate_final_dataset(
        frame,
        target_count=2,
        required_features=["url", "ip_address"],
        required_labels=["phishing", "benign"],
        quality_report=_quality(84.0),
        provenance_dataframe=provenance,
    )

    assert result["passed"] is False
    assert any("Record count mismatch" in error for error in result["errors"])
    assert any("ip_address" in error for error in result["errors"])
    assert any("benign" in error for error in result["errors"])
    assert any("below the required" in error for error in result["errors"])


def test_final_validation_rejects_bad_provenance_and_low_dimension_score():
    frame = pd.DataFrame({
        "label": ["malicious"],
    })
    provenance = pd.DataFrame({"_dataforge_source_type": ["unknown"]})
    quality = {
        "overall_score": 96,
        "metrics": {"validity": {"score": 70, "status": "assessed"}},
    }

    result = validate_final_dataset(
        frame,
        target_count=1,
        quality_report=quality,
        provenance_dataframe=provenance,
    )

    assert result["passed"] is False
    assert any("Invalid provenance" in error for error in result["errors"])
    assert any("validity score" in error for error in result["errors"])


def test_final_validation_rejects_duplicate_columns_and_invalid_arguments():
    duplicate = pd.DataFrame([[1, 2]], columns=["url", "url"])
    with pytest.raises(ValueError, match="duplicate column"):
        validate_final_dataset(duplicate, target_count=1)

    with pytest.raises(ValueError, match="target_count"):
        validate_final_dataset(pd.DataFrame({"url": ["x"]}), target_count=0)
