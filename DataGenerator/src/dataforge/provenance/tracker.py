"""Data provenance and lineage tracking module for DataForge.

Maintains an audit trail for synthetic datasets, tracking creation timestamps,
generator specifications, configurations, and random seeds to support reproducibility.
"""

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence
from pydantic import BaseModel, Field

from dataforge.common.schemas import SyntheticRecord


class ProvenanceEntry(BaseModel):
    """Metadata recording the origin and configuration of a generated synthetic record.

    Attributes:
        record_id: Unique identifier of the associated synthetic record.
        data_type: Domain category (phishing, attack_logs, code, user_behavior).
        generation_method: Engine method used (rule_based, llm, hybrid).
        generator_name: Name of the generator component or model responsible.
        random_seed: PRNG seed specified during generation (if available).
        generation_timestamp: UTC ISO 8601 timestamp of record creation.
        generation_configuration: Parameters and settings active during generation.
    """

    record_id: str
    data_type: str
    generation_method: str
    generator_name: str
    random_seed: Optional[int] = None
    generation_timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    generation_configuration: Dict[str, Any] = Field(default_factory=dict)


class ProvenanceTracker:
    """Tracks, queries, and exports provenance records for synthetic datasets.

    Operates independently of generator implementations to facilitate flexible
    integration across pipelines, engines, and storage layers.

    Note:
        Recording a random seed aids in reproducibility under identical runtime
        conditions, but does not alone guarantee exact replication across differing
        operating systems, library versions, or hardware architectures.
    """

    def __init__(self) -> None:
        """Initialize an empty ProvenanceTracker."""
        self._entries: Dict[str, ProvenanceEntry] = {}

    def __len__(self) -> int:
        """Return the number of tracked provenance entries."""
        return len(self._entries)

    def record(
        self,
        record: Any,
        generator_name: str,
        seed: Optional[int] = None,
        configuration: Optional[Dict[str, Any]] = None,
        timestamp: Optional[str] = None,
    ) -> ProvenanceEntry:
        """Record provenance for a single SyntheticRecord.

        Args:
            record: The SyntheticRecord to track.
            generator_name: Identifier of the generator class or model.
            seed: Optional random seed used for this record.
            configuration: Optional dictionary of generation parameters.
            timestamp: Optional custom ISO 8601 timestamp string.

        Returns:
            The created ProvenanceEntry.

        Raises:
            TypeError: If record is not a SyntheticRecord.
            ValueError: If generator_name is empty or whitespace.
        """
        if not isinstance(record, SyntheticRecord):
            raise TypeError(
                f"Expected SyntheticRecord instance, got {type(record).__name__}."
            )

        if not generator_name or not generator_name.strip():
            raise ValueError("generator_name cannot be empty or whitespace.")

        entry_kwargs: Dict[str, Any] = {
            "record_id": record.record_id,
            "data_type": str(record.data_type),
            "generation_method": str(record.generation_method),
            "generator_name": generator_name.strip(),
            "random_seed": seed,
            "generation_configuration": configuration or {},
        }

        if timestamp:
            entry_kwargs["generation_timestamp"] = timestamp

        entry = ProvenanceEntry(**entry_kwargs)
        self._entries[record.record_id] = entry
        return entry

    def record_batch(
        self,
        records: Sequence[Any],
        generator_name: str,
        seed: Optional[int] = None,
        configuration: Optional[Dict[str, Any]] = None,
    ) -> List[ProvenanceEntry]:
        """Record provenance for multiple SyntheticRecords generated under the same settings.

        Args:
            records: Collection of SyntheticRecord instances.
            generator_name: Name of the generator responsible.
            seed: Random seed applied to this batch.
            configuration: Dictionary of parameters applied to this batch.

        Returns:
            List of created ProvenanceEntry objects.
        """
        return [
            self.record(
                record=r,
                generator_name=generator_name,
                seed=seed,
                configuration=configuration,
            )
            for r in records
        ]

    def get(self, record_id: str) -> ProvenanceEntry:
        """Retrieve the ProvenanceEntry associated with a record_id.

        Args:
            record_id: The ID to query.

        Returns:
            The corresponding ProvenanceEntry.

        Raises:
            ValueError: If record_id is empty or whitespace.
            KeyError: If no entry exists for record_id.
        """
        if not record_id or not str(record_id).strip():
            raise ValueError("record_id cannot be empty or whitespace.")

        cleaned_id = record_id.strip()
        if cleaned_id not in self._entries:
            raise KeyError(f"No provenance entry found for record_id '{cleaned_id}'.")

        return self._entries[cleaned_id]

    def has(self, record_id: str) -> bool:
        """Check if a provenance entry exists for the given record_id."""
        return record_id in self._entries

    def export_json(self, filepath: Optional[str] = None, indent: int = 2) -> str:
        """Export all recorded provenance entries as a JSON string.

        Args:
            filepath: Optional file path to write the JSON output to.
            indent: Indentation spaces for the formatted JSON string.

        Returns:
            The serialized JSON string.
        """
        data = [entry.model_dump() for entry in self._entries.values()]
        json_output = json.dumps(data, indent=indent, default=str)

        if filepath:
            path = Path(filepath)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json_output, encoding="utf-8")

        return json_output
