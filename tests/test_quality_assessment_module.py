import pandas as pd
import pytest

from data_engineering.quality.completeness import assess_completeness
from data_engineering.quality.validity import assess_validity
from data_engineering.quality.consistency import assess_consistency
from data_engineering.quality.uniqueness import assess_uniqueness
from data_engineering.quality.feature_coverage import assess_feature_coverage
from data_engineering.quality.quality_report import generate_quality_report


def test_completeness_reports_missing_values_and_missing_required_columns():
    frame = pd.DataFrame({"url": ["https://a.test", None], "label": [1, 0]})
    result = assess_completeness(frame, ["url", "label", "source_ip"])
    assert result["score"] == pytest.approx(66.67, abs=0.01)
    assert result["missing_required_columns"] == ["source_ip"]
    assert result["missing_by_column"]["source_ip"] == 2
    assert result["status"] == "assessed"


def test_completeness_does_not_claim_perfect_score_for_empty_dataset():
    result = assess_completeness(pd.DataFrame(columns=["url"]), ["url"])
    assert result["score"] is None
    assert result["status"] == "not_assessed"


def test_validity_requires_configured_rules_and_actual_cells():
    frame = pd.DataFrame({"ip": ["192.168.1.1", "not-an-ip"]})
    result = assess_validity(frame, {"ip": "ip"})
    assert result["score"] == 50
    assert result["invalid_by_column"] == {"ip": 1}
    assert assess_validity(frame)["score"] is None
    assert assess_validity(pd.DataFrame({"ip": []}), {"ip": "ip"})["score"] is None


def test_consistency_excludes_null_values_but_reports_violations():
    frame = pd.DataFrame({"label": ["benign", "malicious", None, "unknown"]})
    result = assess_consistency(frame, {"label": {"benign", "malicious"}})
    assert result["checked_values"] == 3
    assert result["violations_by_column"] == {"label": 1}
    assert result["score"] == pytest.approx(66.67, abs=0.01)


def test_uniqueness_is_not_assessed_for_empty_data():
    result = assess_uniqueness(pd.DataFrame(columns=["url"]))
    assert result["score"] is None
    assert result["status"] == "not_assessed"


def test_feature_coverage_reports_missing_and_extra_features():
    result = assess_feature_coverage(
        pd.DataFrame(columns=["url", "label", "source_id"]),
        ["url", "label", "domain"],
    )
    assert result["score"] == pytest.approx(66.67, abs=0.01)
    assert result["missing_features"] == ["domain"]
    assert result["extra_features"] == ["source_id"]


def test_quality_report_excludes_unassessed_dimensions_from_overall_score():
    frame = pd.DataFrame({
        "url": ["https://a.test", "not a url"],
        "label": ["benign", "malicious"],
    })
    report = generate_quality_report(
        frame,
        dataset_id="quality-test",
        domain="phishing",
        required_columns=["url", "label"],
        required_features=["url", "label"],
        validity_rules={"url": "url"},
    )
    assert report["metrics"]["validity"]["score"] == 50
    assert report["metrics"]["consistency"]["score"] is None
    assert report["metrics"]["consistency"]["status"] == "not_assessed"
    measured = [
        metric["score"] for metric in report["metrics"].values()
        if isinstance(metric.get("score"), (int, float))
    ]
    assert report["overall_score"] == round(sum(measured) / len(measured), 2)
    assert "consistency" in report["assessment_summary"]["unassessed_dimensions"]
    assert report["quality_status"] == "needs_review"


def test_quality_report_marks_empty_dataset_insufficient():
    report = generate_quality_report(pd.DataFrame(columns=["url"]), required_columns=["url"])
    assert report["quality_status"] == "insufficient_data"
    assert report["overall_score"] is None
    assert report["metrics"]["uniqueness"]["score"] is None
