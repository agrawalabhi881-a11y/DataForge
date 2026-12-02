from data_acquisition.data_discovery.deduplication import DatasetDeduplicator
from data_acquisition.metadata.source_registry import SourceRegistry
from data_acquisition.services.discovery_service import DiscoveryService


class FakeDiscoveryEngine:
    def __init__(self, candidates):
        self.candidates = candidates
        self.connectors = {}

    def discover(self, requirements, max_results_per_source=10):
        return list(self.candidates)


class StrictChecker:
    def is_license_compliant(self, license_name):
        return license_name in {"MIT", "CC0-1.0"}


def test_discovery_rechecks_connector_claimed_eligible_license():
    service = DiscoveryService(
        discovery_engine=FakeDiscoveryEngine([
            {
                "dataset_id": "owner/repo",
                "name": "Dataset",
                "platform": "GitHub",
                "license": "GPL-3.0",
                "access_status": "eligible",
            }
        ]),
        registry=SourceRegistry(),
        license_checker=StrictChecker(),
    )

    result = service.search_datasets({"query": "dataset"}, register_results=False)

    assert result[0]["access_status"] == "restricted"


def test_discovery_marks_missing_license_unknown():
    service = DiscoveryService(
        discovery_engine=FakeDiscoveryEngine([
            {"dataset_id": "uci-1", "name": "Dataset", "platform": "UCI"}
        ]),
        registry=SourceRegistry(),
        license_checker=StrictChecker(),
    )

    result = service.search_datasets({"query": "dataset"}, register_results=False)

    assert result[0]["access_status"] == "unknown"


def test_discovery_preserves_connector_metadata_for_downstream_pipeline():
    service = DiscoveryService(
        discovery_engine=FakeDiscoveryEngine([
            {
                "dataset_id": "owner/repo",
                "name": "Dataset",
                "platform": "GitHub",
                "license": "MIT",
                "description": "A useful dataset",
                "formats": ["csv", "json"],
                "candidate_files": ["data/train.csv"],
            }
        ]),
        registry=SourceRegistry(),
        license_checker=StrictChecker(),
    )

    result = service.search_datasets({"query": "dataset"}, register_results=False)[0]

    assert result["access_status"] == "eligible"
    assert result["description"] == "A useful dataset"
    assert result["formats"] == ["csv", "json"]
    assert result["candidate_files"] == ["data/train.csv"]


def test_deduplicator_keeps_distinct_datasets_with_similar_names():
    candidates = [
        {"name": "Network Intrusion Dataset", "platform": "GitHub", "dataset_id": "a/data"},
        {"name": "Network Intrusion Dataset", "platform": "UCI", "dataset_id": "42"},
    ]

    assert len(DatasetDeduplicator().deduplicate_sources(candidates)) == 2


def test_deduplicator_removes_same_stable_source_identity():
    candidates = [
        {"name": "Dataset", "platform": "GitHub", "dataset_id": "owner/repo"},
        {"name": "Dataset mirror", "platform": "GitHub", "dataset_id": "owner/repo"},
    ]

    assert len(DatasetDeduplicator().deduplicate_sources(candidates)) == 1


def test_registry_detects_duplicate_using_stored_dataset_identifier():
    registry = SourceRegistry()
    first = registry.register_source({
        "dataset_id": "owner/repo",
        "platform": "GitHub",
        "source_url": "https://github.com/owner/repo",
    })
    second = registry.register_source({
        "dataset_id": "owner/repo",
        "platform": "GitHub",
        "source_url": "https://github.com/owner/repo",
    })

    assert first == second
    assert len(registry.list_sources()) == 1
