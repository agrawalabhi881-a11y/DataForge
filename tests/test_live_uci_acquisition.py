import json
import os
from pathlib import Path

import pandas as pd
import pytest

from data_acquisition.connectors.uci_connector import UCIConnector
from data_acquisition.ingestion.file_validator import FileValidator
from data_acquisition.ingestion.raw_storage import RawStorageManager
from data_acquisition.metadata.provenance import ProvenanceTracker
from data_acquisition.metadata.source_registry import SourceRegistry
from data_acquisition.services.acquisition_service import AcquisitionService
from data_acquisition.connectors.open_data_connector import OpenDataConnector


@pytest.mark.skipif(
    os.getenv("DATAFORGE_RUN_LIVE_SOURCE_TESTS") != "1",
    reason="Set DATAFORGE_RUN_LIVE_SOURCE_TESTS=1 to run the live UCI integration test.",
)
def test_live_uci_acquisition_stops_after_requested_record_count(tmp_path):
    registry = SourceRegistry()
    source_id = registry.register_source({
        "dataset_id": "967",
        "dataset_name": "PhiUSIIL Phishing URL (Website)",
        "platform": "UCI",
        "domain": "phishing",
        "source_url": (
            "https://archive.ics.uci.edu/dataset/967/"
            "phiusiil+phishing+url+(website)"
        ),
        "license": "CC BY 4.0",
        "access_status": "eligible",
    })
    connector = UCIConnector(output_dir=str(tmp_path / "connector-downloads"))
    service = AcquisitionService(
        registry=registry,
        raw_storage=RawStorageManager(str(tmp_path / "storage")),
        validator=FileValidator(),
        provenance=ProvenanceTracker(str(tmp_path / "metadata")),
        connectors={"uci": connector},
    )

    result = service.acquire_dataset(
        source_id,
        connector_name="uci",
        domain="phishing",
        record_limit=17,
    )

    assert result["status"] == "completed", result.get("error")
    assert result["record_limit"] == 17
    assert result["record_count"] == 17

    path = Path(result["storage_uri"])
    assert path.is_file()
    frame = pd.read_csv(path)
    assert len(frame) == 17
    assert {"URL", "Domain", "IsHTTPS", "label"}.issubset(frame.columns)
    # The complete UCI CSV is approximately 56 MB; only the requested rows are stored.
    assert path.stat().st_size < 1_000_000

    provenance_path = Path(result["provenance_uri"])
    provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
    assert provenance["metadata"]["requested_record_limit"] == 17
    assert provenance["metadata"]["records_acquired"] == 17
    assert provenance["metadata"]["acquisition_mode"] == "record_limited_stream"


@pytest.mark.skipif(
    os.getenv("DATAFORGE_RUN_LIVE_SOURCE_TESTS") != "1",
    reason="Set DATAFORGE_RUN_LIVE_SOURCE_TESTS=1 to run live source integration tests.",
)
def test_live_datagov_v4_search_returns_real_catalog_metadata(tmp_path):
    connector = OpenDataConnector(output_dir=str(tmp_path / "datagov-downloads"))

    candidates = connector.search("cybersecurity", max_results=3)

    assert candidates
    assert all(item.get("download_urls") for item in candidates)
    assert all(item.get("platform") == "OpenData" for item in candidates)
    assert all(item.get("dataset_id") and item.get("name") for item in candidates)
    assert all(item.get("access_status") in {"unknown", "restricted"} for item in candidates)
