"""Shared paths for dataset artifacts stored on persistent Railway volumes."""
from __future__ import annotations

import os
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


def storage_root() -> Path:
    """Return the configured artifact directory, creating it when necessary."""
    configured = os.getenv("DATAFORGE_STORAGE_DIR", "storage").strip() or "storage"
    root = Path(configured).expanduser()
    if not root.is_absolute():
        root = PROJECT_ROOT / root
    root.mkdir(parents=True, exist_ok=True)
    return root


def resolve_storage_path(value: str | Path) -> Path:
    """Resolve stored URIs, including legacy 'storage/...' relative URIs."""
    path = Path(value).expanduser()
    if path.is_absolute():
        return path
    parts = path.parts
    if parts and parts[0] == "storage":
        parts = parts[1:]
    return storage_root().joinpath(*parts)
