import pytest

from app.adaptive_engine.decision_config import DecisionConfig
from app.adaptive_engine.gap_analyzer import analyze_data_gaps
from app.adaptive_engine.strategy_selector import select_strategy
from app.schemas.strategy import Requirements, RealDataAssessment, SourceEligibility


def _requirements(**overrides):
    values = {
        "domain": "phishing",
        "record_count": 10,
        "required_features": ["url", "https"],
        "required_labels": ["benign", "malicious"],
    }
    values.update(overrides)
    return Requirements(**values)


def _assessment(**overrides):
    values = {
        "available_record_count": 8,
        "available_features": ["url"],
        "label_counts": {"benign": 4, "malicious": 4},
        "completeness": 0.95,
        "validity": 0.90,
        "consistency": 0.90,
        "relevance": 0.90,
    }
    values.update(overrides)
    return RealDataAssessment(**values)


def _eligible_sources():
    return [
        SourceEligibility(
            source_id=7,
            license_status="verified_open",
            access_ok=True,
            acquired=True,
        )
    ]


def test_gap_analysis_reports_record_feature_and_label_gaps():
    report = analyze_data_gaps(
        _requirements(),
        _assessment(available_record_count=6, label_counts={"benign": 6}),
        _eligible_sources(),
    )
    assert report["status"] == "gaps_found"
    assert report["record_shortfall"] == 4
    assert report["missing_features"] == ["https"]
    assert report["missing_labels"] == ["malicious"]
    assert {gap["type"] for gap in report["gaps"]} >= {
        "records", "features", "labels"
    }


def test_gap_analysis_reports_class_minimum_shortfall():
    report = analyze_data_gaps(
        _requirements(record_count=20),
        _assessment(
            available_record_count=20,
            available_features=["url", "https"],
            label_counts={"benign": 19, "malicious": 1},
        ),
        _eligible_sources(),
    )
    assert report["class_minimum_counts"] == {"malicious": 1}
    assert any(gap["type"] == "class_balance" for gap in report["gaps"])


def test_gap_analysis_marks_missing_eligible_source_as_critical():
    report = analyze_data_gaps(
        _requirements(),
        _assessment(),
        [],
    )
    assert report["status"] == "gaps_found"
    assert report["summary"]["critical_gaps"] >= 1
    assert report["eligible_source_ids"] == []


def test_gap_analysis_reports_quality_dimensions_below_minimum():
    report = analyze_data_gaps(
        _requirements(),
        _assessment(validity=0.20),
        _eligible_sources(),
        DecisionConfig(min_quality_per_dimension=0.5),
    )
    assert report["quality"]["validity"]["below_minimum"] is True
    assert any(
        gap["type"] == "quality" and gap["dimension"] == "validity"
        for gap in report["gaps"]
    )


def test_gap_analysis_is_sufficient_when_all_requirements_are_met():
    report = analyze_data_gaps(
        _requirements(),
        _assessment(
            available_record_count=10,
            available_features=["url", "https"],
            label_counts={"benign": 5, "malicious": 5},
        ),
        _eligible_sources(),
    )
    assert report["status"] == "sufficient"
    assert report["gaps"] == []
    assert report["record_coverage"] == 1.0


def test_strategy_selector_exposes_gap_analysis_in_decision_metrics():
    decision = select_strategy(
        _requirements(),
        _assessment(),
        _eligible_sources(),
    )
    assert "gap_analysis" in decision.metrics
    assert decision.metrics["gap_analysis"]["record_shortfall"] == 2
    assert decision.strategy == "real_plus_synthetic"
