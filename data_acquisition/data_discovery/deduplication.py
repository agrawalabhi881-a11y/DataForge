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

    def _identity(self, candidate: Dict[str, Any]):
        platform = str(candidate.get("platform") or "").strip().lower()
        dataset_id = str(candidate.get("dataset_id") or candidate.get("dataset_identifier") or "").strip().lower()
        source_url = str(candidate.get("source_url") or candidate.get("url") or "").strip()
        if source_url:
            return ("url", self._normalize_url(source_url))
        if dataset_id:
            return ("id", platform, dataset_id)
        return None

    def deduplicate_sources(self, candidate_datasets: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Deduplicate only on stable source identity; preserve distinct IDs and URLs."""
        self.logger.info("Running identity-based deduplication across %d candidates.", len(candidate_datasets))
        unique_datasets = []
        seen = set()
        for candidate in candidate_datasets:
            identity = self._identity(candidate)
            if identity is not None and identity in seen:
                self.logger.info("Duplicate source identity skipped: %s", identity)
                continue
            if identity is not None:
                seen.add(identity)
            unique_datasets.append(candidate)
        self.logger.info("Deduplication complete. Retained %d unique datasets.", len(unique_datasets))
        return unique_datasets
