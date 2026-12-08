from pathlib import Path

from app.core.storage import resolve_storage_path, storage_root


def test_storage_root_uses_configured_persistent_directory(monkeypatch, tmp_path):
    configured = tmp_path / "dataforge-volume"
    monkeypatch.setenv("DATAFORGE_STORAGE_DIR", str(configured))

    assert storage_root() == configured
    assert configured.is_dir()


def test_resolve_storage_path_supports_legacy_storage_uri(monkeypatch, tmp_path):
    configured = tmp_path / "dataforge-volume"
    monkeypatch.setenv("DATAFORGE_STORAGE_DIR", str(configured))

    assert resolve_storage_path("storage/processed/DF_000001.csv") == (
        configured / "processed" / "DF_000001.csv"
    )


def test_resolve_storage_path_preserves_absolute_paths(monkeypatch, tmp_path):
    configured = tmp_path / "dataforge-volume"
    absolute_file = tmp_path / "existing.csv"
    monkeypatch.setenv("DATAFORGE_STORAGE_DIR", str(configured))

    assert resolve_storage_path(absolute_file) == absolute_file
