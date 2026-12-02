"""Auditable cross-source deduplication orchestration."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from data_engineering.cleaning.duplicate_removal import (
    DuplicateResult,
    remove_duplicates,
)


PROVENANCE_COLUMNS = {
    "_dataforge_source_id",
    "_dataforge_source_platform",
}


@dataclass
class DeduplicationResult:
    dataframe: pd.DataFrame
    duplicate_records: pd.DataFrame
    report: dict[str, Any]
    transformations: list[dict[str, Any]]


def deduplicate_dataset(
    dataframe: pd.DataFrame,
    *,
    subset: list[str] | None = None,
    keep: str = "first",
) -> DeduplicationResult:
    """Remove exact duplicate data rows across sources, retaining provenance.

    Provenance columns are excluded from row identity by default so the same
    record discovered from two different sources is not counted twice.
    If a caller supplies subset, those columns define identity explicitly.
    Original input is never mutated; the first occurrence is retained.
    """
    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("dataframe must be a pandas DataFrame")
    if not dataframe.columns.is_unique:
        raise ValueError("DataFrame column names must be unique")
    if keep not in {"first", "last"}:
        raise ValueError("keep must be 'first' or 'last'")

    identity_columns = subset
    if identity_columns is None:
        identity_columns = [
            str(column) for column in dataframe.columns
            if column not in PROVENANCE_COLUMNS
        ]
    if not identity_columns:
        raise ValueError("No data columns are available for duplicate identity")
    missing = [column for column in identity_columns if column not in dataframe.columns]
    if missing:
        raise ValueError(f"Identity columns not found: {missing}")

    result: DuplicateResult = remove_duplicates(
        dataframe,
        subset=identity_columns,
        keep=keep,
    )
    report = {
        **result.statistics,
        "identity_columns": identity_columns,
        "provenance_columns_excluded": [
            column for column in PROVENANCE_COLUMNS
            if column in dataframe.columns and column not in identity_columns
        ],
        "retention_policy": keep,
        "removed_record_count": int(len(result.duplicate_records)),
        "retained_record_count": int(len(result.dataframe)),
        "source_rows_preserved": True,
    }
    transformations = [{
        "operation": "cross_source_duplicate_removal",
        "identity_columns": identity_columns,
        "retention_policy": keep,
        "rows_before": int(len(dataframe)),
        "rows_after": int(len(result.dataframe)),
        "rows_removed": int(len(result.duplicate_records)),
        "total_records": int(result.statistics["total_records"]),
        "duplicate_records": int(result.statistics["duplicate_records"]),
        "duplicate_percentage": result.statistics["duplicate_percentage"],
        "provenance_columns_excluded": report["provenance_columns_excluded"],
    }]
    return DeduplicationResult(
        dataframe=result.dataframe,
        duplicate_records=result.duplicate_records,
        report=report,
        transformations=transformations,
    )
