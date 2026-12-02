from app.adaptive_engine.strategy_selector import select_strategy
from app.schemas.strategy import Requirements, RealDataAssessment, SourceEligibility


def requirements(**overrides):
    values = {
        "domain": "phishing",
        "record_count": 10,
        "required_features": ["url"],
        "required_labels": ["benign", "malicious"],
    }
    values.update(overrides)
    return Requirements(**values)


def assessment(**overrides):
    values = {
        "available_record_count": 10,
        "available_features": ["url"],
        "label_counts": {"benign": 5, "malicious": 5},
        "completeness": 0.95,
        "validity": 0.95,
        "consistency": 0.95,
        "relevance": 0.95,
    }
    values.update(overrides)
    return RealDataAssessment(**values)


def sources():
    return [
        SourceEligibility(
            source_id=1,
            license_status="verified_open",
            access_ok=True,
            acquired=True,
        )
    ]


def test_synthetic_only_preference_forces_all_synthetic():
    decision = select_strategy(
        requirements(data_preference="synthetic_only"),
        assessment(),
        sources(),
    )
    assert decision.strategy == "synthetic_only"
    assert decision.generation_plan.records_to_generate == 10
    assert decision.generation_plan.real_records_to_use == 0


def test_synthetic_preferred_uses_mixed_when_real_data_is_eligible():
    decision = select_strategy(
        requirements(data_preference="synthetic_preferred"),
        assessment(),
        sources(),
    )
    assert decision.strategy == "real_plus_synthetic"
    assert decision.generation_plan.records_to_generate == 1
    assert decision.generation_plan.real_records_to_use == 9


def test_real_only_preference_never_creates_a_generation_plan():
    decision = select_strategy(
        requirements(record_count=20, data_preference="real_only"),
        assessment(),
        sources(),
    )
    assert decision.strategy == "real_only"
    assert decision.generation_plan is None
    assert any("Synthetic fallback is disabled" in reason for reason in decision.reasons)


def test_disabled_synthetic_fallback_preserves_real_only_strategy():
    decision = select_strategy(
        requirements(record_count=20, allow_synthetic_fallback=False),
        assessment(),
        sources(),
    )
    assert decision.strategy == "real_only"
    assert decision.generation_plan is None


def test_both_preference_generates_a_mixed_plan_even_when_real_is_sufficient():
    decision = select_strategy(
        requirements(data_preference="both"),
        assessment(),
        sources(),
    )
    assert decision.strategy == "real_plus_synthetic"
    assert decision.generation_plan.real_records_to_use == 9
    assert decision.generation_plan.records_to_generate == 1


def test_default_preference_remains_adaptive_real_only_when_sufficient():
    decision = select_strategy(
        requirements(),
        assessment(),
        sources(),
    )
    assert decision.strategy == "real_only"
    assert decision.generation_plan is None
