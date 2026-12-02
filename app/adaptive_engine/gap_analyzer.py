"""Structured sufficiency and gap analysis for real dataset candidates.

This module is deliberately read-only: it measures what is missing and leaves
strategy selection and synthetic generation to their respective components.
"""
from __future__ import annotations

from app.adaptive_engine import sufficiency_checker as check
from app.adaptive_engine.decision_config import DEFAULT_CONFIG, DecisionConfig
from app.schemas.strategy import Requirements, RealDataAssessment, SourceEligibility


def analyze_data_gaps(
    requirements: Requirements,
    assessment: RealDataAssessment,
    sources: list[SourceEligibility],
    config: DecisionConfig = DEFAULT_CONFIG,
) -> dict:
    """Return record, feature, label, class-balance, quality and source gaps."""
    target = requirements.record_count
    available = assessment.available_record_count
    required_features = check._unique(requirements.required_features)
    required_labels = check._unique(requirements.required_labels)

    feature_coverage, missing_features = check.feature_gap(
        required_features, assessment.available_features
    )
    label_coverage, missing_labels, label_counts = check.label_gap(
        required_labels, assessment.label_counts
    )
    eligible_source_ids, source_warnings = check.split_sources(sources, config)

    record_shortfall = max(0, target - available)
    record_coverage = min(1.0, available / target) if target else 1.0
    class_minimums = check.class_shortfalls(
        required_labels, label_counts, target, config
    )
    quality_scores = check.quality_scores(assessment)
    quality_gaps = {
        name: {
            "score": score,
            "minimum_required": config.min_quality_per_dimension,
            "below_minimum": score < config.min_quality_per_dimension,
            "below_acceptable": score < config.acceptable_quality,
        }
        for name, score in quality_scores.items()
    }

    gaps = []
    if not eligible_source_ids:
        gaps.append({
            "type": "source_eligibility",
            "severity": "critical",
            "message": "No acquired source with a verified permitted license is available.",
        })
    if available == 0:
        gaps.append({
            "type": "records",
            "severity": "critical",
            "message": "No usable real records were acquired.",
            "required": target,
            "available": 0,
            "missing": target,
        })
    elif record_shortfall:
        gaps.append({
            "type": "records",
            "severity": "high",
            "message": f"{record_shortfall} requested record(s) are not covered by real data.",
            "required": target,
            "available": available,
            "missing": record_shortfall,
        })

    if missing_features:
        gaps.append({
            "type": "features",
            "severity": "high" if feature_coverage < config.min_feature_coverage_for_real else "medium",
            "message": "Required features are absent from the acquired real data.",
            "missing": missing_features,
            "coverage": round(feature_coverage, 4),
        })
    if missing_labels:
        gaps.append({
            "type": "labels",
            "severity": "high" if label_coverage < config.min_label_coverage_for_real else "medium",
            "message": "Required labels have no real examples.",
            "missing": missing_labels,
            "coverage": round(label_coverage, 4),
        })
    if class_minimums:
        gaps.append({
            "type": "class_balance",
            "severity": "medium",
            "message": "Required classes are below their configured minimum counts.",
            "minimum_counts": class_minimums,
        })
    for name, detail in quality_gaps.items():
        if detail["below_minimum"]:
            gaps.append({
                "type": "quality",
                "severity": "high",
                "dimension": name,
                "score": detail["score"],
                "minimum_required": detail["minimum_required"],
                "message": f"Real data {name} is below the minimum acceptable threshold.",
            })

    return {
        "status": "sufficient" if not gaps else "gaps_found",
        "target_record_count": target,
        "real_record_count": available,
        "record_coverage": round(record_coverage, 4),
        "record_shortfall": record_shortfall,
        "feature_coverage": round(feature_coverage, 4),
        "missing_features": missing_features,
        "label_coverage": round(label_coverage, 4),
        "missing_labels": missing_labels,
        "observed_label_counts": label_counts,
        "class_minimum_counts": class_minimums,
        "quality": quality_gaps,
        "eligible_source_ids": eligible_source_ids,
        "source_warnings": source_warnings,
        "gaps": gaps,
        "summary": {
            "gap_count": len(gaps),
            "critical_gaps": sum(gap["severity"] == "critical" for gap in gaps),
            "high_gaps": sum(gap["severity"] == "high" for gap in gaps),
            "medium_gaps": sum(gap["severity"] == "medium" for gap in gaps),
        },
    }
