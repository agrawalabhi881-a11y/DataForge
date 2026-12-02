import inspect
import logging
import time
from pathlib import Path
from typing import Any, Dict, Optional

from data_acquisition.connectors.base_connector import BaseConnector
from data_acquisition.ingestion.download_manager import DownloadManager
from data_acquisition.ingestion.file_validator import FileValidator
from data_acquisition.ingestion.raw_storage import RawStorageManager
from data_acquisition.metadata.provenance import ProvenanceTracker
from data_acquisition.metadata.source_registry import SourceRegistry
from data_acquisition.ingestion.streaming_download import count_records

logger = logging.getLogger(__name__)


class AcquisitionService:
    """Acquire, validate, preserve, checksum, and register real source files."""

    def __init__(
        self,
        registry: Optional[SourceRegistry] = None,
        download_manager: Optional[DownloadManager] = None,
        raw_storage: Optional[RawStorageManager] = None,
        validator: Optional[FileValidator] = None,
        provenance: Optional[ProvenanceTracker] = None,
        connectors: Optional[Dict[str, BaseConnector]] = None,
    ):
        self.registry = registry or SourceRegistry()
        self.raw_storage = raw_storage or RawStorageManager()
        self.download_manager = download_manager or DownloadManager(raw_storage=self.raw_storage)
        self.validator = validator or FileValidator()
        self.provenance = provenance or ProvenanceTracker()
        self.connectors: Dict[str, BaseConnector] = dict(connectors or {})
        self._jobs: Dict[str, Dict[str, Any]] = {}
        self.logger = logging.getLogger(self.__class__.__name__)

    def register_connector(self, name: str, connector: BaseConnector) -> None:
        self.connectors[name.strip().lower()] = connector

    def _find_source(self, dataset_id: str) -> Optional[Dict[str, Any]]:
        source = self.registry.get_source(dataset_id)
        if source:
            return source
        for item in self.registry.list_sources():
            identifiers = {
                str(item.get("dataset_identifier") or ""),
                str(item.get("dataset_id") or ""),
                str(item.get("source_url") or ""),
            }
            if dataset_id in identifiers:
                return item
        return None

    def _resolve_connector(self, platform_key: str) -> Optional[BaseConnector]:
        key = (platform_key or "").strip().lower().replace("_", "").replace("-", "")
        if not key:
            return None
        aliases = {
            "github": {"github"},
            "uci": {"uci"},
            "opendata": {"opendata", "ckan"},
        }
        accepted = aliases.get(key, {key})
        for name, connector in self.connectors.items():
            normalized = name.strip().lower().replace("_", "").replace("-", "")
            if normalized in accepted:
                return connector
        return None

    @staticmethod
    def _safe_filename(filename: Optional[str]) -> Optional[str]:
        if filename is None:
            return None
        # Treat both Windows and POSIX separators as path boundaries.
        name = str(filename).replace("\\", "/").split("/")[-1].strip()
        if name in {"", ".", ".."}:
            raise ValueError("filename must be a plain file name, not a path.")
        safe = "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in name)
        if safe in {"", ".", ".."}:
            raise ValueError("filename contains no usable characters.")
        return safe

    def acquire_dataset(
        self,
        dataset_id: str,
        download_url: Optional[str] = None,
        connector_name: Optional[str] = None,
        domain: Optional[str] = None,
        filename: Optional[str] = None,
        expected_sha256: Optional[str] = None,
        extract_archives: bool = False,
        record_limit: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Acquire a source, optionally stopping after a bounded number of records."""
        safe_filename = self._safe_filename(filename)
        if record_limit is not None and (
            isinstance(record_limit, bool) or int(record_limit) < 1
        ):
            raise ValueError("record_limit must be a positive integer.")
        if record_limit is not None:
            record_limit = int(record_limit)
        source_record = self._find_source(dataset_id)
        source_id = source_record["source_id"] if source_record else self.registry.register_source(
            {
                "dataset_name": dataset_id,
                "dataset_identifier": dataset_id,
                "domain": domain,
                "source_url": download_url or (
                    dataset_id if str(dataset_id).startswith(("http://", "https://")) else None
                ),
                "platform": connector_name,
            }
        )
        resolved_domain = domain or (source_record or {}).get("domain")
        resolved_url = (
            download_url
            or (source_record or {}).get("download_url")
            or (
                dataset_id
                if str(dataset_id).startswith(("http://", "https://"))
                else None
            )
        )
        resolved_platform = (
            connector_name or (source_record or {}).get("platform") or ""
        ).lower()

        job_id = f"acq_{source_id}_{int(time.time() * 1000)}"
        job_info: Dict[str, Any] = {
            "job_id": job_id,
            "source_id": source_id,
            "status": "pending",
            "storage_uri": None,
            "checksum": None,
            "provenance_uri": None,
            "file_size_bytes": None,
            "record_count": None,
            "record_limit": record_limit,
            "error": None,
        }
        self._jobs[job_id] = job_info
        self.registry.update_download_status(source_id, status="downloading")
        job_info["status"] = "downloading"

        downloaded_file: Optional[str] = None
        try:
            connector = self._resolve_connector(resolved_platform)
            download_fn = (
                getattr(connector, "download", None)
                or getattr(connector, "download_dataset", None)
            ) if connector else None

            if callable(download_fn):
                target_ref = (
                    (source_record or {}).get("dataset_identifier")
                    or (source_record or {}).get("dataset_id")
                    or dataset_id
                )
                download_kwargs = {}
                if safe_filename:
                    download_kwargs["filename"] = safe_filename
                if record_limit is not None:
                    parameters = inspect.signature(download_fn).parameters
                    supports_limit = (
                        "max_records" in parameters
                        or any(
                            parameter.kind == inspect.Parameter.VAR_KEYWORD
                            for parameter in parameters.values()
                        )
                    )
                    if not supports_limit:
                        raise RuntimeError(
                            f"Connector '{resolved_platform}' does not support bounded acquisition; "
                            "refusing to download the complete resource."
                        )
                    download_kwargs["max_records"] = record_limit
                downloaded_file = download_fn(target_ref, **download_kwargs)
                if not downloaded_file:
                    raise RuntimeError(f"Connector download returned no file for '{target_ref}'.")
                source_path = Path(downloaded_file)
                if not source_path.exists() or not source_path.is_file():
                    raise FileNotFoundError("Connector returned a path that is not an existing file.")

                checksum = self.download_manager.compute_sha256(source_path)
                source_name = Path(source_path.name)
                raw_filename = (
                    f"{source_name.stem}_n{record_limit}_{checksum[:12]}{source_name.suffix}"
                    if record_limit is not None
                    else f"{source_name.stem}_{checksum[:12]}{source_name.suffix}"
                )
                raw_dir = self.raw_storage.get_source_dir(resolved_domain, source_id)
                raw_destination = raw_dir / raw_filename
                if raw_destination.exists():
                    if self.download_manager.compute_sha256(raw_destination) != checksum:
                        raise FileExistsError(
                            f"Existing raw artifact checksum mismatch at '{raw_destination}'."
                        )
                    stored_path = raw_destination
                else:
                    raw_stored = self.raw_storage.store_raw_file(
                        source_file=source_path,
                        domain=resolved_domain,
                        source_id=source_id,
                        target_filename=raw_filename,
                    )
                    stored_path = Path(raw_stored)

            elif resolved_url and resolved_url.startswith(("http://", "https://")):
                result = self.download_manager.download_file(
                    url=resolved_url,
                    source_id=source_id,
                    domain=resolved_domain,
                    filename=safe_filename,
                    expected_sha256=expected_sha256,
                    extract_archives=extract_archives,
                    max_records=record_limit,
                )
                if result.get("status") != "completed" or not result.get("storage_uri"):
                    raise RuntimeError(result.get("error") or "Download did not complete.")
                stored_path = Path(result["storage_uri"])
                checksum = result.get("checksum")
            else:
                raise ValueError(
                    f"No direct HTTP download URL or matching connector available for '{dataset_id}'."
                )

            validate_fn = (
                getattr(self.validator, "validate_file", None)
                or getattr(self.validator, "validate", None)
            )
            if not callable(validate_fn):
                raise RuntimeError("No file validation function is configured.")
            if validate_fn(str(stored_path)) is not True:
                raise ValueError(f"Downloaded file failed validation: '{stored_path}'.")

            file_size = stored_path.stat().st_size
            record_count = count_records(stored_path)
            provenance_uri = None
            try:
                provenance_uri = self.provenance.record_provenance(
                    dataset_name=(source_record or {}).get("dataset_name") or dataset_id,
                    source_platform=resolved_platform or "direct_url",
                    file_path=str(stored_path),
                    additional_metadata={
                        "source_id": source_id,
                        "source_url": (source_record or {}).get("source_url") or resolved_url,
                        "license": (source_record or {}).get("license"),
                        "sha256": checksum,
                        "requested_record_limit": record_limit,
                        "records_acquired": record_count,
                        "acquisition_mode": (
                            "record_limited_stream" if record_limit is not None
                            else "complete_resource"
                        ),
                    },
                )
            except Exception:
                self.logger.exception("Provenance recording failed after successful acquisition.")

            self.registry.update_download_status(
                source_id=source_id,
                status="completed",
                storage_uri=str(stored_path),
                checksum=checksum,
            )
            self.registry.update_source(source_id, {
                "file_size_bytes": file_size,
                "provenance_uri": provenance_uri,
                "record_limit": record_limit,
                "record_count": record_count,
            })
            job_info.update({
                "status": "completed",
                "storage_uri": str(stored_path),
                "checksum": checksum,
                "provenance_uri": provenance_uri,
                "file_size_bytes": file_size,
                "record_count": record_count,
                "record_limit": record_limit,
                "error": None,
            })
            return dict(job_info)

        except Exception as exc:
            error = str(exc)
            self.logger.error("Acquisition failed for source_id='%s': %s", source_id, error)
            self.registry.update_download_status(source_id, status="failed", error=error)
            job_info.update({"status": "failed", "error": error})
            return dict(job_info)

    def get_acquisition_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Returns a copy of the current acquisition job state."""
        job = self._jobs.get(job_id)
        return dict(job) if job else None
