
import json
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin
from urllib.request import Request, urlopen

from data_acquisition.connectors.base_connector import BaseConnector
from data_acquisition.ingestion.streaming_download import download_resource

logger = logging.getLogger(__name__)


class UCIConnector(BaseConnector):
    """Connector for the UCI Machine Learning Repository."""

    BASE_ARCHIVE_URL = "https://archive.ics.uci.edu"
    API_BASE_URL = f"{BASE_ARCHIVE_URL}/api"

    # Verified specifically against the official UCI dataset page.
    # Do not infer this license for other UCI dataset IDs.
    VERIFIED_LICENSES = {
        "967": "CC BY 4.0",
    }

    def __init__(self, output_dir: str = "data/raw/uci"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.logger = logging.getLogger(self.__class__.__name__)

    def _build_headers(self, accept: str = "application/json") -> Dict[str, str]:
        return {
            "Accept": accept,
            "User-Agent": "DataForge-Acquisition-Engine/1.0",
        }

    def _request_json(self, url: str) -> Any:
        request = Request(url, headers=self._build_headers())

        try:
            with urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            self.logger.error(
                "HTTP error %s requesting UCI endpoint (%s): %s",
                exc.code, url, exc.reason,
            )
            raise
        except URLError as exc:
            self.logger.error(
                "Network error requesting UCI endpoint (%s): %s",
                url, exc.reason,
            )
            raise

    def authenticate(self) -> bool:
        """UCI public API does not require authentication."""
        return True

    @staticmethod
    def _extract_data(payload: Any) -> Any:
        if isinstance(payload, dict):
            return payload.get("data", payload)
        return payload

    def search(self, query: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """Search UCI and enrich results with their actual metadata."""
        self.logger.info("Searching UCI for: %s", query)

        params = urlencode({
            "filter": "python",
            "search": query,
        })
        endpoint = f"{self.API_BASE_URL}/datasets/list?{params}"

        try:
            payload = self._request_json(endpoint)
        except Exception:
            self.logger.exception("UCI search failed for query: %s", query)
            return []

        raw_items = self._extract_data(payload)

        if isinstance(raw_items, dict):
            raw_items = raw_items.get("datasets", [])

        if not isinstance(raw_items, list):
            self.logger.warning("Unexpected UCI search response structure.")
            return []

        results: List[Dict[str, Any]] = []

        for item in raw_items[:max_results]:
            if not isinstance(item, dict):
                continue

            dataset_id = str(
                item.get("uci_id") or item.get("id") or ""
            ).strip()

            if not dataset_id:
                continue

            # The list endpoint's URL is the actual downloadable CSV.
            direct_data_url = item.get("url")

            metadata = self.get_metadata(dataset_id) or {}

            result = {
                "dataset_id": dataset_id,
                "name": metadata.get("name") or item.get("name") or dataset_id,
                "platform": "UCI",
                "source_url": metadata.get("source_url")
                or f"{self.BASE_ARCHIVE_URL}/dataset/{dataset_id}",
                "data_url": metadata.get("data_url") or direct_data_url,
                "download_url": metadata.get("data_url") or direct_data_url,
                "description": metadata.get("description", ""),
                "num_instances": metadata.get("num_instances"),
                "num_features": metadata.get("num_features"),
                "features": metadata.get("features", []),
                "target_col": metadata.get("target_col"),
                "tasks": metadata.get("tasks", []),
                "license": metadata.get("license"),
            }

            results.append(result)

        self.logger.info("UCI search returned %d enriched candidates.", len(results))
        return results

    def get_metadata(self, dataset_id: str) -> Optional[Dict[str, Any]]:
        """Fetch metadata using the UCI dataset API."""
        if not dataset_id:
            self.logger.error("Empty UCI dataset ID.")
            return None

        params = urlencode({"id": str(dataset_id)})
        endpoint = f"{self.API_BASE_URL}/dataset?{params}"

        try:
            payload = self._request_json(endpoint)
        except Exception:
            self.logger.exception(
                "Failed to retrieve UCI metadata for dataset %s",
                dataset_id,
            )
            return None

        record = self._extract_data(payload)

        if not isinstance(record, dict):
            self.logger.warning(
                "Unexpected metadata response for UCI dataset %s",
                dataset_id,
            )
            return None

        resolved_id = str(
            record.get("uci_id") or record.get("id") or dataset_id
        )

        variables = record.get("variables") or []
        features = [
            variable["name"]
            for variable in variables
            if isinstance(variable, dict)
            and variable.get("role", "").lower() == "feature"
            and variable.get("name")
        ]

        repository_url = (
            record.get("repository_url")
            or f"{self.BASE_ARCHIVE_URL}/dataset/{resolved_id}"
        )

        data_url = record.get("data_url")

        return {
            "dataset_id": resolved_id,
            "name": record.get("name") or resolved_id,
            "platform": "UCI",
            "source_url": repository_url,
            "data_url": data_url,
            "download_url": data_url,
            "description": record.get("abstract") or record.get("description") or "",
            "area": record.get("area"),
            "tasks": record.get("tasks") or [],
            "num_instances": record.get("num_instances"),
            "num_features": record.get("num_features"),
            "features": features,
            "variables": variables,
            "target_col": record.get("target_col") or [],
            "license": self.VERIFIED_LICENSES.get(resolved_id),
            "license_url": repository_url,
            "dataset_doi": record.get("dataset_doi"),
        }

    def download(
        self,
        dataset_id: str,
        filename: Optional[str] = None,
        max_records: Optional[int] = None,
    ) -> Optional[str]:
        """Download a dataset by UCI ID or direct HTTP(S) URL."""
        reference = str(dataset_id).strip()
        safe_folder = re.sub(r"[^A-Za-z0-9_.-]+", "_", reference) or "uci_dataset"

        if reference.startswith(("http://", "https://")):
            download_url = reference
        else:
            metadata = self.get_metadata(reference)
            download_url = metadata.get("data_url") if metadata else None

        if not download_url:
            self.logger.error(
                "No verified direct download URL available for UCI reference %s",
                reference,
            )
            return None

        target_dir = self.output_dir / safe_folder
        target_dir.mkdir(parents=True, exist_ok=True)

        raw_name = filename or Path(download_url.split("?")[0]).name or "data.csv"
        clean_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", raw_name)
        output_file = target_dir / clean_name

        try:
            self.logger.info(
                "Downloading UCI dataset %s (record limit: %s)",
                reference,
                max_records,
            )
            download_resource(
                download_url,
                output_file,
                headers=self._build_headers("*/*"),
                max_records=max_records,
                timeout=120,
            )
            if not output_file.exists() or output_file.stat().st_size == 0:
                raise ValueError("Downloaded UCI file is empty.")
            self.logger.info("UCI download completed: %s", output_file)
            return str(output_file)

        except ValueError:
            output_file.unlink(missing_ok=True)
            raise
        except Exception:
            self.logger.exception("UCI download failed for %s", reference)
            output_file.unlink(missing_ok=True)
            return None

    def download_dataset(
        self,
        dataset_ref: str,
        filename: Optional[str] = None,
    ) -> Optional[str]:
        return self.download(dataset_id=dataset_ref, filename=filename)

    def fetch_datasets(
        self,
        query: str,
        max_results: int = 10,
    ) -> List[Dict[str, Any]]:
        return self.search(query=query, max_results=max_results)

    def download_data(
        self,
        dataset_id: str,
        filename: Optional[str] = None,
    ) -> Optional[str]:
        return self.download(dataset_id=dataset_id, filename=filename)
