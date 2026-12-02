"""Final acceptance gate for DataForge pipeline outputs."""
from __future__ import annotations

from typing import Any

import pandas as pd


def validate_final_dataset(
    dataframe: pd.DataFrame,
    *,
    target_count: int,
    required_features: list[str] | None = None,
    required_labels: list[str] | None = None,
    quality_report: dict[str, Any] | None = None,
    provenance_dataframe: pd.DataFrame | None = None,
    minimum_quality_score: float = 90.0,
) -> dict[str, Any]:
    """Validate the exact pre-export frame and return an auditable pass/fail report.

    Unassessed quality dimensions are disclosed but do not silently count as
    perfect scores. Required schema, labels, exact count, provenance and measured
    quality are hard acceptance checks.
    """
    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("dataframe must be a pandas DataFrame")
    if isinstance(target_count, bool) or not isinstance(target_count, int) or target_count < 1:
        raise ValueError("target_count must be a positive integer")
    if not 0 <= minimum_quality_score <= 100:
        raise ValueError("minimum_quality_score must be between 0 and 100")
    if not dataframe.columns.is_unique:
        raise ValueError("Final dataset contains duplicate column names")
    provenance_frame = dataframe if provenance_dataframe is None else provenance_dataframe
    if not isinstance(provenance_frame, pd.DataFrame):
        raise TypeError("provenance_dataframe must be a pandas DataFrame")
    if not provenance_frame.columns.is_unique:
        raise ValueError("Provenance dataset contains duplicate column names")

    required_features = list(required_features or [])
    required_labels = list(required_labels or [])
    errors: list[str] = []
    warnings: list[str] = []

    actual_count = len(dataframe)
    if actual_count != target_count:
        errors.append(f"Record count mismatch: expected {target_count}, found {actual_count}.")

    missing_features = [name for name in required_features if name not in dataframe.columns]
    if missing_features:
        errors.append("Missing required feature columns: " + ", ".join(missing_features) + ".")

    if required_labels:
        if "label" not in dataframe.columns:
            errors.append("Required labels were specified but the final dataset has no 'label' column.")
            observed_labels: list[str] = []
            missing_labels = required_labels
        else:
            observed_labels = [
                str(value) for value in dataframe["label"].dropna().unique()
            ]
            observed_folded = {value.casefold() for value in observed_labels}
            missing_labels = [
                value for value in required_labels
                if value.casefold() not in observed_folded
            ]
            if missing_labels:
                errors.append("Required labels are absent: " + ", ".join(missing_labels) + ".")
    else:
        observed_labels = (
            [str(value) for value in dataframe["label"].dropna().unique()]
            if "label" in dataframe else []
        )
        missing_labels = []

    internal_columns = [
        str(column) for column in dataframe.columns
        if str(column).startswith("_dataforge_")
    ]
    if internal_columns:
        errors.append("Internal provenance columns leaked into the export frame: " + ", ".join(internal_columns) + ".")

    provenance_counts: dict[str, int] = {}
    if "_dataforge_source_type" in provenance_frame.columns:
        provenance_counts = {
            str(key): int(value)
            for key, value in provenance_frame["_dataforge_source_type"].value_counts(dropna=False).items()
        }
        invalid_provenance = set(provenance_counts) - {"real", "synthetic"}
        if invalid_provenance:
            errors.append("Invalid provenance values: " + ", ".join(sorted(invalid_provenance)) + ".")
        if sum(provenance_counts.values()) != actual_count:
            errors.append("Provenance counts do not reconcile with final record count.")
    elif len(provenance_frame):
        errors.append("Final dataset is missing row-level source provenance.")

    quality_report = quality_report or {}
    overall_score = quality_report.get("overall_score")
    if not isinstance(overall_score, (int, float)):
        errors.append("No measured overall quality score is available.")
    elif float(overall_score) < minimum_quality_score:
        errors.append(
            f"Overall quality score {float(overall_score):.2f} is below the required {minimum_quality_score:.2f}."
        )

    metrics = quality_report.get("metrics") or {}
    for metric_name, metric in metrics.items():
        if not isinstance(metric, dict):
            continue
        if metric.get("status") == "not_assessed":
            warnings.append(f"{metric_name} was not assessed.")
        score = metric.get("score")
        if metric.get("status") == "assessed" and isinstance(score, (int, float)):
            if float(score) < minimum_quality_score:
                errors.append(
                    f"{metric_name} score {float(score):.2f} is below {minimum_quality_score:.2f}."
                )

    if not metrics:
        warnings.append("No per-dimension quality metrics were supplied.")

    return {
        "status": "passed" if not errors else "failed",
        "passed": not errors,
        "record_count": actual_count,
        "target_record_count": target_count,
        "required_features": required_features,
        "missing_features": missing_features,
        "required_labels": required_labels,
        "observed_labels": observed_labels,
        "missing_labels": missing_labels,
        "provenance_counts": provenance_counts,
        "overall_quality_score": overall_score,
        "minimum_quality_score": minimum_quality_score,
        "errors": errors,
        "warnings": warnings,
    }
