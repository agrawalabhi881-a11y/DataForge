from pathlib import Path

from data_acquisition.ingestion.raw_storage import RawStorageManager
from data_acquisition.metadata.source_registry import SourceRegistry
from data_acquisition.services.acquisition_service import AcquisitionService


class FakeConnector:
    def __init__(self, file_path):
        self.file_path = Path(file_path)
        self.calls = []

    def download(self, dataset_id, filename=None):
        self.calls.append((dataset_id, filename))
        return str(self.file_path)


class FakeValidator:
    def __init__(self, valid=True):
        self.valid = valid
        self.seen = []

    def validate_file(self, path):
        self.seen.append(path)
        return self.valid


class FakeDownloadManager:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text("url,data\nhttps://example.com,1\n", encoding="utf-8")

    @staticmethod
    def compute_sha256(path):
        import hashlib
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()

    def download_file(self, **kwargs):
        return {
            "status": "completed",
            "storage_uri": str(self.path),
            "checksum": self.compute_sha256(self.path),
        }


class FakeProvenance:
    def record_provenance(self, **kwargs):
        return "metadata/provenance.json"


def test_connector_acquisition_stores_validated_file_and_provenance(tmp_path):
    source_file = tmp_path / "download" / "records.csv"
    source_file.parent.mkdir()
    source_file.write_text("url,label\nhttps://example.com,benign\n", encoding="utf-8")
    registry = SourceRegistry()
    source_id = registry.register_source({
        "dataset_id": "owner/repo",
        "dataset_name": "Example",
        "platform": "GitHub",
        "domain": "phishing",
        "license": "MIT",
    })
    connector = FakeConnector(source_file)
    validator = FakeValidator()
    service = AcquisitionService(
        registry=registry,
        raw_storage=RawStorageManager(str(tmp_path / "storage")),
        validator=validator,
        provenance=FakeProvenance(),
        connectors={"github": connector},
    )

    result = service.acquire_dataset(source_id)

    assert result["status"] == "completed"
    assert Path(result["storage_uri"]).exists()
    assert result["checksum"]
    assert result["provenance_uri"] == "metadata/provenance.json"
    assert validator.seen == [result["storage_uri"]]
    assert connector.calls == [("owner/repo", None)]
    stored = registry.get_source(source_id)
    assert stored["download_status"] == "completed"
    assert stored["checksum"] == result["checksum"]
    assert stored["provenance_uri"] == "metadata/provenance.json"


def test_failed_file_validation_marks_source_failed(tmp_path):
    source_file = tmp_path / "bad.csv"
    source_file.write_text("not,a,valid,table", encoding="utf-8")
    registry = SourceRegistry()
    source_id = registry.register_source({
        "dataset_id": "owner/repo",
        "platform": "GitHub",
        "domain": "phishing",
    })
    service = AcquisitionService(
        registry=registry,
        raw_storage=RawStorageManager(str(tmp_path / "storage")),
        validator=FakeValidator(valid=False),
        connectors={"github": FakeConnector(source_file)},
    )

    result = service.acquire_dataset(source_id)

    assert result["status"] == "failed"
    assert "failed validation" in result["error"]
    assert registry.get_source(source_id)["download_status"] == "failed"


def test_direct_url_can_be_used_as_dataset_identifier(tmp_path):
    registry = SourceRegistry()
    service = AcquisitionService(
        registry=registry,
        raw_storage=RawStorageManager(str(tmp_path / "storage")),
        download_manager=FakeDownloadManager(tmp_path / "download" / "records.csv"),
        validator=FakeValidator(),
        provenance=FakeProvenance(),
    )

    result = service.acquire_dataset("https://example.com/records.csv", domain="phishing")

    assert result["status"] == "completed"
    assert Path(result["storage_uri"]).exists()


def test_filename_rejects_empty_and_sanitizes_path_components():
    assert AcquisitionService._safe_filename("../../records.csv") == "records.csv"
    assert AcquisitionService._safe_filename(r"..\\records.csv") == "records.csv"

    import pytest
    with pytest.raises(ValueError):
        AcquisitionService._safe_filename("../")


def test_connector_resolution_uses_platform_aliases():
    service = AcquisitionService(connectors={"open_data": object(), "github": object()})

    assert service._resolve_connector("OpenData") is service.connectors["open_data"]
    assert service._resolve_connector("GitHub") is service.connectors["github"]
    assert service._resolve_connector("unknown") is None


def test_raw_storage_filename_cannot_escape_source_directory(tmp_path):
    import pytest

    source = tmp_path / "input.csv"
    source.write_text("a,b\n1,2\n", encoding="utf-8")
    storage = RawStorageManager(str(tmp_path / "storage"))

    with pytest.raises(FileNotFoundError):
        # A traversal-looking name is reduced to a safe basename; the copy itself
        # must remain inside the source directory.
        storage.store_raw_file(
            source_file=source,
            domain="../outside",
            source_id="SRC_001",
            target_filename="../../outside.csv",
        )

    stored = storage.store_raw_file(
        source_file=source,
        domain="../outside",
        source_id="SRC_001",
        target_filename="../../inside.csv",
    )
    assert stored.name == "inside.csv"
    assert storage.raw_root in stored.parents
