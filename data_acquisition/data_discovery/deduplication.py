import logging
from typing import Any, Dict, List
from urllib.parse import urlsplit, urlunsplit

logger = logging.getLogger(__name__)


class DatasetDeduplicator:
    """Remove repeated source identities without dropping distinct same-named datasets."""

    def __init__(self, similarity_threshold: float = 0.85):
        # Kept for constructor compatibility; names alone are not safe identity keys.
        self.similarity_threshold = similarity_threshold
        self.logger = logging.getLogger(self.__class__.__name__)

    @staticmethod
    def _normalize_url(value: str) -> str:
        parts = urlsplit(value.strip())
        if not parts.scheme or not parts.netloc:
            return value.strip().rstrip("/")
        return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"), parts.query, ""))

    def _identities(self, candidate: Dict[str, Any]):
        platform = str(candidate.get("platform") or "").strip().lower()
        dataset_id = str(candidate.get("dataset_id") or candidate.get("dataset_identifier") or "").strip().lower()
        source_url = str(candidate.get("source_url") or candidate.get("url") or "").strip()
        identities = set()
        if dataset_id:
            identities.add(("id", platform, dataset_id))
        if source_url:
            identities.add(("url", self._normalize_url(source_url)))
        return identities

    def deduplicate_sources(self, candidate_datasets: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Deduplicate on stable IDs/URLs; similar titles alone are not proof of identity."""
        self.logger.info("Running identity-based deduplication across %d candidates.", len(candidate_datasets))
        unique_datasets = []
        seen = set()
        for candidate in candidate_datasets:
            identities = self._identities(candidate)
            if identities and identities.intersection(seen):
                self.logger.info("Duplicate source identity skipped: %s", identities.intersection(seen))
                continue
            seen.update(identities)
            unique_datasets.append(candidate)
        self.logger.info("Deduplication complete. Retained %d unique datasets.", len(unique_datasets))
        return unique_datasets
