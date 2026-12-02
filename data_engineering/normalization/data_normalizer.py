"""Conservative in-memory normalization for acquired tabular datasets.

The raw acquired file is never modified. Normalization is explicit, auditable,
and intentionally avoids guessing data types or rewriting categorical labels.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd


@dataclass
class NormalizationResult:
    dataframe: pd.DataFrame
    report: dict[str, Any]


def normalize_dataframe(dataframe: pd.DataFrame) -> NormalizationResult:
    """Trim header/value whitespace and standardize blank strings as missing.

    Column-name collisions after trimming are rejected rather than silently
    merging or overwriting columns. Non-string values and label spellings are
    preserved exactly.
    """
    if not isinstance(dataframe, pd.DataFrame):
        raise TypeError("dataframe must be a pandas DataFrame")
    if not dataframe.columns.is_unique:
        raise ValueError("Column names must be unique before normalization.")

    result = dataframe.copy(deep=True)
    original_columns = [str(column) for column in result.columns]
    normalized_columns = [column.strip() for column in original_columns]
    if any(not column for column in normalized_columns):
        raise ValueError("Column names cannot be empty after whitespace normalization.")
    if len(normalized_columns) != len(set(normalized_columns)):
        raise ValueError(
            "Column-name normalization would create duplicate columns; resolve the collision explicitly."
        )

    renamed = [
        {"source": old, "target": new}
        for old, new in zip(original_columns, normalized_columns)
        if old != new
    ]
    result.columns = normalized_columns

    trimmed_cells = {}
    blank_cells = {}
    for column in result.columns:
        if pd.api.types.is_object_dtype(result[column].dtype) or pd.api.types.is_string_dtype(result[column].dtype):
            values = result[column]
            stripped = values.map(lambda value: value.strip() if isinstance(value, str) else value)
            changed = int((values.astype("string") != stripped.astype("string")).fillna(False).sum())
            blanks = int((stripped.map(lambda value: isinstance(value, str) and value == "")).sum())
            result[column] = stripped.replace("", pd.NA)
            if changed:
                trimmed_cells[column] = changed
            if blanks:
                blank_cells[column] = blanks

    report = {
        "rows_before": int(len(dataframe)),
        "rows_after": int(len(result)),
        "columns_before": int(len(dataframe.columns)),
        "columns_after": int(len(result.columns)),
        "renamed_columns": renamed,
        "trimmed_string_cells": trimmed_cells,
        "blank_strings_converted_to_missing": blank_cells,
        "rows_dropped": 0,
        "type_inference_performed": False,
        "labels_rewritten": False,
        "raw_source_modified": False,
    }
    return NormalizationResult(dataframe=result, report=report)
