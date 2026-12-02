"""Schema-safe merging of acquired real and generated synthetic records."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

PROVENANCE_COLUMN = "_dataforge_source_type"
VALID_STRATEGIES = {"real_only", "synthetic_only", "real_plus_synthetic"}


@dataclass
class DatasetMergeResult:
    dataframe: pd.DataFrame
    report: dict[str, Any]


def _validated_frame(frame: pd.DataFrame | None, expected_source: str) -> pd.DataFrame:
    if frame is None:
        return pd.DataFrame()
    if not isinstance(frame, pd.DataFrame):
        raise TypeError(f"{expected_source} input must be a pandas DataFrame or None.")
    if not frame.columns.is_unique:
        raise ValueError(f"{expected_source} input contains duplicate column names.")
    result = frame.copy(deep=True)
    if result.empty:
        return result
    if PROVENANCE_COLUMN not in result.columns:
        raise ValueError(
            f"{expected_source} input is missing required {PROVENANCE_COLUMN!r} provenance."
        )
    observed = set(result[PROVENANCE_COLUMN].dropna().astype(str).unique())
    if observed != {expected_source}:
        raise ValueError(
            f"{expected_source} input has invalid provenance values: {sorted(observed)}."
        )
    return result


def merge_datasets(
    real_dataframe: pd.DataFrame | None,
    synthetic_dataframe: pd.DataFrame | None,
    *,
    strategy: str,
    target_count: int,
) -> DatasetMergeResult:
    """Merge real/synthetic frames with deterministic schema alignment and audit data.

    Real columns retain their original order. Synthetic-only columns are appended
    in their original order. Missing values are introduced only where one input
    does not provide a column; input frames are never mutated.
    """
    if strategy not in VALID_STRATEGIES:
        raise ValueError(f"Unsupported dataset merge strategy: {strategy!r}.")
    if isinstance(target_count, bool) or not isinstance(target_count, int) or target_count < 1:
        raise ValueError("target_count must be a positive integer.")

    real = _validated_frame(real_dataframe, "real")
    synthetic = _validated_frame(synthetic_dataframe, "synthetic")

    if strategy == "real_only" and not synthetic.empty:
        raise ValueError("real_only strategy cannot merge synthetic records.")
    if strategy == "synthetic_only" and not real.empty:
        raise ValueError("synthetic_only strategy cannot merge real records.")

    real_columns = list(real.columns)
    synthetic_columns = list(synthetic.columns)
    merged_columns = real_columns + [
        column for column in synthetic_columns if column not in real_columns
    ]
    real_missing = [column for column in merged_columns if column not in real_columns]
    synthetic_missing = [column for column in merged_columns if column not in synthetic_columns]

    aligned = []
    if not real.empty:
        aligned.append(real.reindex(columns=merged_columns))
    if not synthetic.empty:
        aligned.append(synthetic.reindex(columns=merged_columns))
    if not aligned:
        raise ValueError("Cannot merge: both real and synthetic inputs are empty.")

    combined = pd.concat(aligned, ignore_index=True, sort=False)
    rows_before_limit = len(combined)
    combined = combined.head(target_count).copy()
    real_count = int((combined[PROVENANCE_COLUMN] == "real").sum())
    synthetic_count = int((combined[PROVENANCE_COLUMN] == "synthetic").sum())

    if strategy != "real_only" and len(combined) != target_count:
        raise ValueError(
            f"{strategy} strategy requires exactly {target_count} records, "
            f"but only {len(combined)} could be merged."
        )
    if strategy == "synthetic_only" and synthetic_count != len(combined):
        raise ValueError("synthetic_only merge contains non-synthetic records.")
    if strategy == "real_only" and synthetic_count:
        raise ValueError("real_only merge contains synthetic records.")

    dtype_mismatches = []
    if not real.empty and not synthetic.empty:
        for column in real_columns:
            if column in synthetic_columns:
                real_dtype = str(real[column].dtype)
                synthetic_dtype = str(synthetic[column].dtype)
                if real_dtype != synthetic_dtype:
                    dtype_mismatches.append({
                        "column": str(column),
                        "real_dtype": real_dtype,
                        "synthetic_dtype": synthetic_dtype,
                    })

    report = {
        "strategy": strategy,
        "target_record_count": target_count,
        "rows_before_limit": rows_before_limit,
        "rows_after_merge": len(combined),
        "rows_trimmed": rows_before_limit - len(combined),
        "real_records": real_count,
        "synthetic_records": synthetic_count,
        "total_records": len(combined),
        "column_order": [str(column) for column in merged_columns],
        "real_input_columns": [str(column) for column in real_columns],
        "synthetic_input_columns": [str(column) for column in synthetic_columns],
        "columns_missing_from_real": [str(column) for column in real_missing],
        "columns_missing_from_synthetic": [str(column) for column in synthetic_missing],
        "schema_aligned": True,
        "schema_differences_detected": bool(real_missing or synthetic_missing or dtype_mismatches),
        "dtype_mismatches": dtype_mismatches,
        "inputs_modified": False,
    }
    return DatasetMergeResult(dataframe=combined, report=report)
