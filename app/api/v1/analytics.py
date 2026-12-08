"""Authenticated dataset profiling, validation diagnostics and comparison APIs."""
from __future__ import annotations

from pathlib import Path
from urllib.parse import urlsplit
import ipaddress

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.services.dataset_service import get_owned_dataset
from app.core.storage import resolve_storage_path

router = APIRouter(prefix="/analytics", tags=["Dataset Intelligence"])
MAX_PROFILE_BYTES = 100 * 1024 * 1024
MAX_PROFILE_ROWS = 200_000


def _dataset_frame(dataset):
    if not dataset.storage_uri:
        raise HTTPException(status.HTTP_409_CONFLICT, "Dataset has no persisted artifact.")
    path = resolve_storage_path(dataset.storage_uri)
    if not path.is_file():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Dataset artifact is missing.")
    if path.stat().st_size > MAX_PROFILE_BYTES:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Dataset exceeds the 100 MB profiling limit.")
    suffix = path.suffix.lower()
    try:
        if suffix == ".csv":
            frame = pd.read_csv(path, nrows=MAX_PROFILE_ROWS)
        elif suffix == ".json":
            frame = pd.read_json(path, orient="records")
        elif suffix == ".jsonl":
            frame = pd.read_json(path, orient="records", lines=True, nrows=MAX_PROFILE_ROWS)
        elif suffix == ".parquet":
            frame = pd.read_parquet(path)
        elif suffix == ".xlsx":
            frame = pd.read_excel(path, nrows=MAX_PROFILE_ROWS)
        else:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Unsupported dataset format: {suffix}")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Could not read dataset artifact: {type(exc).__name__}") from exc
    if len(frame) > MAX_PROFILE_ROWS:
        frame = frame.head(MAX_PROFILE_ROWS)
    return frame


def _column_profile(frame: pd.DataFrame) -> list[dict]:
    columns = []
    for name in frame.columns:
        series = frame[name]
        non_null = series.dropna()
        item = {
            "name": str(name),
            "dtype": str(series.dtype),
            "total": int(len(series)),
            "missing": int(series.isna().sum()),
            "missing_percent": round(float(series.isna().mean() * 100), 2) if len(series) else 0,
            "unique": int(series.nunique(dropna=True)),
            "unique_percent": round(float(series.nunique(dropna=True) / len(series) * 100), 2) if len(series) else 0,
        }
        if pd.api.types.is_numeric_dtype(series) and len(non_null):
            numeric = pd.to_numeric(series, errors="coerce").dropna()
            if len(numeric):
                item["numeric"] = {
                    "min": float(numeric.min()), "max": float(numeric.max()),
                    "mean": round(float(numeric.mean()), 4),
                    "median": float(numeric.median()),
                }
        else:
            item["top_values"] = [
                {"value": str(value), "count": int(count)}
                for value, count in series.value_counts(dropna=False).head(8).items()
            ]
        columns.append(item)
    return columns


def _validation(frame: pd.DataFrame, domain: str) -> dict:
    checks = []
    missing_cells = int(frame.isna().sum().sum())
    checks.append({"name": "Missing values", "status": "passed" if missing_cells == 0 else "warning",
                   "count": missing_cells, "message": f"{missing_cells} missing cell(s) across the dataset."})
    duplicate_rows = int(frame.duplicated().sum()) if len(frame.columns) else 0
    checks.append({"name": "Duplicate records", "status": "passed" if duplicate_rows == 0 else "failed",
                   "count": duplicate_rows, "message": f"{duplicate_rows} exact duplicate row(s)."})
    if "label" in frame.columns:
        missing_labels = int(frame["label"].isna().sum())
        checks.append({"name": "Label completeness", "status": "passed" if missing_labels == 0 else "failed",
                       "count": missing_labels, "message": f"{missing_labels} record(s) have no label."})
    url_column = next((c for c in ("url", "URL", "uri") if c in frame.columns), None)
    if domain in {"phishing", "phishing_urls"} and url_column:
        invalid = 0
        for value in frame[url_column].dropna():
            try:
                parsed = urlsplit(str(value))
                valid = parsed.scheme.lower() in {"http", "https"} and bool(parsed.hostname)
                if valid:
                    try:
                        ipaddress.ip_address(parsed.hostname)
                    except ValueError:
                        valid = "." in parsed.hostname or parsed.hostname == "localhost"
                invalid += not valid
            except (ValueError, TypeError):
                invalid += 1
        checks.append({"name": "URL structure", "status": "passed" if invalid == 0 else "failed",
                       "count": int(invalid), "message": f"{invalid} malformed URL value(s); this checks syntax, not maliciousness."})
    constant_columns = [str(c) for c in frame.columns if frame[c].nunique(dropna=False) <= 1]
    checks.append({"name": "Constant columns", "status": "warning" if constant_columns else "passed",
                   "count": len(constant_columns), "message": "Columns with at most one distinct value: " + (", ".join(constant_columns) if constant_columns else "none") + "."})
    return {"checks": checks, "duplicate_records": duplicate_rows, "missing_cells": missing_cells,
            "constant_columns": constant_columns,
            "limitations": ["URL checks validate syntax only; they do not determine whether a URL is phishing.",
                            "Label correctness requires trusted ground truth and cannot be inferred from URL shape alone."]}


@router.get("/datasets/{dataset_id}/profile", summary="Profile real persisted dataset records")
def profile_dataset(dataset_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    dataset = get_owned_dataset(db, owner_id=user.id, dataset_id=dataset_id)
    if dataset is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Dataset not found")
    frame = _dataset_frame(dataset)
    distribution = {}
    if "label" in frame.columns:
        distribution = {str(k) if pd.notna(k) else "<missing>": int(v)
                        for k, v in frame["label"].value_counts(dropna=False).items()}
    profile = {
        "dataset_id": dataset.id, "dataset_name": dataset.name, "domain": dataset.domain,
        "record_count": int(len(frame)), "stored_record_count": int(dataset.record_count),
        "profiled_rows": int(len(frame)), "truncated": len(frame) >= MAX_PROFILE_ROWS,
        "column_count": int(len(frame.columns)), "duplicate_records": int(frame.duplicated().sum()) if len(frame.columns) else 0,
        "label_distribution": distribution, "columns": _column_profile(frame),
        "validation": _validation(frame, dataset.domain),
        "preview": frame.head(25).astype(object).where(pd.notna(frame.head(25)), None).to_dict(orient="records"),
    }
    return profile


@router.get("/compare", summary="Compare two owned datasets")
def compare_datasets(
    left_id: int = Query(ge=1), right_id: int = Query(ge=1),
    db: Session = Depends(get_db), user: User = Depends(get_current_user),
):
    if left_id == right_id:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Choose two different datasets.")
    left = get_owned_dataset(db, owner_id=user.id, dataset_id=left_id)
    right = get_owned_dataset(db, owner_id=user.id, dataset_id=right_id)
    if left is None or right is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "One or both datasets were not found.")
    a, b = _dataset_frame(left), _dataset_frame(right)
    a_cols, b_cols = set(map(str, a.columns)), set(map(str, b.columns))
    common = sorted(a_cols & b_cols)
    def labels(frame):
        if "label" not in frame:
            return {}
        return {str(k) if pd.notna(k) else "<missing>": int(v)
                for k, v in frame["label"].value_counts(dropna=False).items()}
    return {
        "left": {"id": left.id, "name": left.name, "domain": left.domain, "record_count": len(a)},
        "right": {"id": right.id, "name": right.name, "domain": right.domain, "record_count": len(b)},
        "schema": {"common_columns": common, "left_only": sorted(a_cols - b_cols), "right_only": sorted(b_cols - a_cols)},
        "labels": {"left": labels(a), "right": labels(b)},
        "quality": {
            "left_duplicate_rows": int(a.duplicated().sum()) if len(a.columns) else 0,
            "right_duplicate_rows": int(b.duplicated().sum()) if len(b.columns) else 0,
            "left_missing_cells": int(a.isna().sum().sum()),
            "right_missing_cells": int(b.isna().sum().sum()),
        },
        "limitations": ["Comparison uses persisted records and compares exact labels/schema; it does not claim semantic equivalence or label correctness."],
    }
