import json
import logging
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import Request, urlopen

from data_acquisition.connectors.base_connector import BaseConnector
from data_acquisition.ingestion.streaming_download import download_resource

logger = logging.getLogger(__name__)


class OpenDataConnector(BaseConnector):
    """Connector for the current Data.gov Catalog API v4."""

    DEFAULT_BASE_URL = "https://api.gsa.gov/technology/datagov/v4"

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        output_dir: str = "data/raw/open_data",
        api_key: Optional[str] = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.api_key = api_key or os.getenv("DATAFORGE_OPENDATA_API_KEY") or "DEMO_KEY"
        self._metadata_cache: Dict[str, Dict[str, Any]] = {}
        self.logger = logging.getLogger(self.__class__.__name__)

    def _build_headers(self, accept: str = "application/json") -> Dict[str, str]:
        return {
            "Accept": accept,
            "User-Agent": "DataForge-Acquisition-Engine/1.0",
            "X-Api-Key": self.api_key,
        }

    def _request_json(self, url: str) -> Any:
        request = Request(url, headers=self._build_headers())
        try:
            with urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            self.logger.error(
                "Data.gov API HTTP error %s for %s: %s",
                exc.code,
                url,
                exc.reason,
            )
            raise
        except URLError as exc:
            self.logger.error("Data.gov API network error for %s: %s", url, exc.reason)
            raise

    @staticmethod
    def _metadata_from_result(item: Dict[str, Any]) -> Dict[str, Any]:
        dcat = item.get("dcat") or {}
        distributions = dcat.get("distribution") or []
        resources: List[Dict[str, Any]] = []
        for distribution in distributions:
            if not isinstance(distribution, dict):
                continue
            download_url = distribution.get("downloadURL") or distribution.get("downloadUrl")
            if not download_url:
                # accessURL can be a landing page or API endpoint, not necessarily a file.
                continue
            resources.append({
                "id": distribution.get("identifier"),
                "name": distribution.get("title") or distribution.get("description"),
                "format": distribution.get("format"),
                "media_type": distribution.get("mediaType"),
                "url": download_url,
            })

        access_level = str(dcat.get("accessLevel") or item.get("accessLevel") or "").strip().lower()
        access_status = "unknown" if access_level == "public" else "restricted"
        license_value = dcat.get("license") or item.get("license")
        dataset_id = item.get("slug") or item.get("identifier") or ""

        metadata = {
            "dataset_id": dataset_id,
            "identifier": item.get("identifier"),
            "name": item.get("title") or dataset_id,
            "platform": "OpenData",
            "source_url": dcat.get("landingPage") or item.get("landingPage") or item.get("harvest_record"),
            "description": dcat.get("description") or item.get("description") or "",
            "license": license_value,
            "license_url": license_value,
            "access_status": access_status,
            "resources": resources,
            "download_urls": [resource["url"] for resource in resources],
            "formats": sorted({
                str(resource.get("format") or resource.get("media_type") or "").lower()
                for resource in resources
                if resource.get("format") or resource.get("media_type")
            }),
            "updated_at": dcat.get("modified") or item.get("last_harvested_date"),
            "publisher": (
                (dcat.get("publisher") or {}).get("name")
                if isinstance(dcat.get("publisher"), dict)
                else item.get("publisher")
            ),
        }
        return metadata

    def authenticate(self) -> bool:
        """Verify access to the live catalog search endpoint."""
        try:
            self._request_json(f"{self.base_url}/search?per_page=1")
            return True
        except Exception:
            self.logger.exception("Data.gov Catalog API authentication/connectivity check failed.")
            return False

    def search(self, query: str, max_results: int = 10) -> List[Dict[str, Any]]:
        """Search Data.gov v4 and normalize DCAT-US dataset/distribution metadata."""
        limit = max(1, min(int(max_results), 100))
        params = urlencode({"q": query, "per_page": limit})
        url = f"{self.base_url}/search?{params}"
        try:
            payload = self._request_json(url)
        except Exception:
            self.logger.exception("Data.gov search failed for query %r.", query)
            return []

        results = payload.get("results", []) if isinstance(payload, dict) else []
        normalized: List[Dict[str, Any]] = []
        for item in results[:limit]:
            if not isinstance(item, dict):
                continue
            metadata = self._metadata_from_result(item)
            if not metadata.get("dataset_id") or not metadata.get("resources"):
                # Catalog records without a direct downloadable distribution are
                # metadata-only and cannot satisfy DataForge's dataset acquisition.
                continue
            self._metadata_cache[str(metadata["dataset_id"])] = metadata
            if metadata.get("identifier"):
                self._metadata_cache[str(metadata["identifier"])] = metadata
            normalized.append({
                "dataset_id": metadata["dataset_id"],
                "name": metadata["name"],
                "platform": "OpenData",
                "source_url": metadata["source_url"],
                "description": metadata["description"],
                "license": metadata["license"],
                "license_url": metadata["license_url"],
                "access_status": metadata["access_status"],
                "formats": metadata["formats"],
                "download_urls": metadata["download_urls"],
                "download_url": metadata["download_urls"][0] if metadata["download_urls"] else None,
                "updated_at": metadata["updated_at"],
                "publisher": metadata["publisher"],
            })
        self.logger.info("Data.gov v4 returned %d dataset candidates.", len(normalized))
        return normalized

    def get_metadata(self, dataset_id: str) -> Optional[Dict[str, Any]]:
        """Return cached search metadata or resolve a slug/identifier through v4 search."""
        if not dataset_id:
            return None
        cached = self._metadata_cache.get(str(dataset_id))
        if cached:
            return dict(cached)

        params = urlencode({"q": str(dataset_id), "per_page": 25})
        try:
            payload = self._request_json(f"{self.base_url}/search?{params}")
        except Exception:
            self.logger.exception("Could not resolve Data.gov dataset %s.", dataset_id)
            return None

        for item in payload.get("results", []) if isinstance(payload, dict) else []:
            if not isinstance(item, dict):
                continue
            metadata = self._metadata_from_result(item)
            if str(dataset_id) in {
                str(metadata.get("dataset_id") or ""),
                str(metadata.get("identifier") or ""),
            }:
                self._metadata_cache[str(metadata["dataset_id"])] = metadata
                if metadata.get("identifier"):
                    self._metadata_cache[str(metadata["identifier"])] = metadata
                return dict(metadata)
        return None

    @staticmethod
    def _resource_extension(resource: Dict[str, Any]) -> str:
        url = str(resource.get("url") or "")
        extension = Path(urlsplit(url).path).suffix.lower()
        if extension:
            return extension
        value = str(resource.get("format") or resource.get("media_type") or "").lower()
        aliases = {
            "csv": ".csv",
            "text/csv": ".csv",
            "tsv": ".tsv",
            "text/tab-separated-values": ".tsv",
            "jsonl": ".jsonl",
            "application/x-ndjson": ".jsonl",
            "ndjson": ".ndjson",
            "parquet": ".parquet",
            "application/vnd.apache.parquet": ".parquet",
            "json": ".json",
            "application/json": ".json",
            "zip": ".zip",
            "application/zip": ".zip",
        }
        return aliases.get(value, "")

    def download(
        self,
        dataset_id: str,
        filename: Optional[str] = None,
        max_records: Optional[int] = None,
    ) -> Optional[str]:
        """Download one real Data.gov distribution, optionally stopping at max_records."""
        metadata = self.get_metadata(dataset_id)
        if not metadata:
            self.logger.warning("No Data.gov metadata found for %s.", dataset_id)
            return None

        resources = metadata.get("resources") or []
        if filename:
            matching = [
                resource for resource in resources
                if filename.casefold() in str(resource.get("name") or resource.get("url") or "").casefold()
            ]
            if matching:
                resources = matching

        if max_records is not None:
            supported = {".csv", ".tsv", ".jsonl", ".ndjson"}
            resources = [
                resource for resource in resources
                if self._resource_extension(resource) in supported
            ]
            if not resources:
                raise ValueError(
                    "Data.gov dataset has no CSV, TSV, or JSONL distribution for bounded acquisition."
                )
        else:
            priority = {".csv": 0, ".parquet": 1, ".jsonl": 2, ".json": 3, ".tsv": 4, ".zip": 5}
            resources = sorted(
                resources,
                key=lambda resource: priority.get(self._resource_extension(resource), 99),
            )

        if not resources:
            self.logger.warning("Data.gov dataset %s has no direct downloadable distributions.", dataset_id)
            return None

        resource = resources[0]
        target_url = str(resource["url"])
        resolved_url = urljoin(self.base_url + "/", target_url)
        extension = self._resource_extension(resource)
        raw_name = Path(urlsplit(resolved_url).path).name or str(resource.get("name") or "dataset_resource")
        if not Path(raw_name).suffix and extension:
            raw_name += extension
        clean_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", raw_name)
        if max_records is not None:
            path = Path(clean_name)
            clean_name = f"{path.stem}_first_{int(max_records)}{path.suffix}"
        safe_folder = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(dataset_id)) or "open_data_item"
        target_dir = self.output_dir / safe_folder
        target_dir.mkdir(parents=True, exist_ok=True)
        output_file = target_dir / clean_name

        try:
            download_resource(
                resolved_url,
                output_file,
                headers={"User-Agent": "DataForge-Acquisition-Engine/1.0", "Accept": "*/*"},
                max_records=max_records,
                timeout=120,
                chunk_size=8192,
            )
            return str(output_file)
        except ValueError:
            output_file.unlink(missing_ok=True)
            raise
        except Exception:
            self.logger.exception("Data.gov distribution download failed: %s", resolved_url)
            output_file.unlink(missing_ok=True)
            return None

    def download_dataset(
        self,
        dataset_ref: str,
        filename: Optional[str] = None,
        max_records: Optional[int] = None,
    ) -> Optional[str]:
        return self.download(dataset_id=dataset_ref, filename=filename, max_records=max_records)

    def fetch_datasets(self, query: str, max_results: int = 10) -> List[Dict[str, Any]]:
        return self.search(query=query, max_results=max_results)

    def download_data(
        self,
        dataset_id: str,
        filename: Optional[str] = None,
        max_records: Optional[int] = None,
    ) -> Optional[str]:
        return self.download(dataset_id=dataset_id, filename=filename, max_records=max_records)
