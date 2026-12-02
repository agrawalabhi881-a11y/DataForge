"""DataForge - Data Engineering: structured quality reporting."""
from typing import Any
import pandas as pd
from .completeness import assess_completeness
from .validity import assess_validity
from .uniqueness import assess_uniqueness
from .consistency import assess_consistency
from .class_balance import assess_class_balance
from .feature_coverage import assess_feature_coverage


def generate_quality_report(
    df: pd.DataFrame,
    *,
    dataset_id: str | None = None,
    domain: str | None = None,
    required_columns: list[str] | None = None,
    required_features: list[str] | None = None,
    validity_rules: dict[str, str] | None = None,
    allowed_values: dict[str, Any] | None = None,
    unique_subset: list[str] | None = None,
    label_column: str | None = "label",
    minimum_score: float = 90.0,
) -> dict:
    """Report measured dimensions only; unconfigured dimensions are not scored."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a DataFrame")
    if not 0 <= minimum_score <= 100:
        raise ValueError("minimum_score must be between 0 and 100")

    metrics = {
        "completeness": assess_completeness(df, required_columns or None),
        "validity": assess_validity(df, validity_rules),
        "uniqueness": assess_uniqueness(df, unique_subset),
        "consistency": assess_consistency(df, allowed_values),
    }
    if required_features is not None:
        metrics["feature_coverage"] = assess_feature_coverage(df, required_features)
    if label_column is not None and label_column in df:
        metrics["class_balance"] = assess_class_balance(df, label_column)

    measured = [
        metric["score"] for metric in metrics.values()
        if isinstance(metric.get("score"), (int, float))
    ]
    overall = round(sum(measured) / len(measured), 2) if measured else None
    warnings = []
    for name, metric in metrics.items():
        if metric.get("status") == "not_assessed":
            warnings.append(f"{name.replace('_', ' ').capitalize()} was not assessed: no applicable rules, requirements, or records.")
    if required_features is None:
        warnings.append("Required features not supplied; feature coverage not assessed.")
    if label_column is None or label_column not in df:
        warnings.append("Label column unavailable; class balance not assessed.")
    quality_status = (
        "insufficient_data" if df.empty
        else "needs_review" if warnings
        else "validated" if overall is not None and overall >= minimum_score
        else "needs_improvement"
    )
    return {
        "dataset_id": dataset_id, "domain": domain, "record_count": len(df),
        "quality_status": quality_status, "overall_score": overall,
        "metrics": metrics, "warnings": warnings,
        "assessment_summary": {
            "measured_dimensions": [name for name, metric in metrics.items() if metric.get("status") == "assessed"],
            "unassessed_dimensions": [name for name, metric in metrics.items() if metric.get("status") == "not_assessed"],
            "score_method": "arithmetic mean of measured metric scores; unassessed metrics excluded",
        },
    }
