"""Privacy evaluation module for DataForge.

Performs baseline privacy audits on synthetic datasets, checking for internal duplicates,
identifier collisions, and exact record leakage against reference training data.
"""

import json
from typing import Any, List, Optional, Sequence, Set
from pydantic import BaseModel, Field

from dataforge.common.schemas import SyntheticRecord


class PrivacyReport(BaseModel):
    """Structured report summarizing synthetic dataset privacy evaluations.

    Attributes:
        total_records: Total number of synthetic records evaluated.
        duplicate_records: Count of duplicate records within the synthetic set.
        duplicate_ids: Count of record identifier collisions.
        matching_reference_records: Number of synthetic records matching reference data.
        privacy_warnings: Advisory notices regarding detected privacy risks.
        privacy_score: Normalized privacy index between 0.0 (high risk) and 1.0 (minimal risk).
    """

    total_records: int
    duplicate_records: int
    duplicate_ids: int = 0
    matching_reference_records: int
    privacy_warnings: List[str] = Field(default_factory=list)
    privacy_score: float = Field(..., ge=0.0, le=1.0)


class PrivacyEvaluator:
    """Evaluates privacy risks, data memorization, and record duplication.

    Audits synthetic datasets for:
    1. Internal record duplication and mode collapse.
    2. Primary key / record_id collisions.
    3. Exact-match memorization against reference/training datasets.

    Note:
        These basic checks evaluate empirical memorization and uniqueness.
        They do NOT provide formal differential privacy guarantees or preclude
        sophisticated statistical re-identification attacks.
    """

    def _canonical_payload(self, record: SyntheticRecord) -> str:
        """Create a deterministic JSON string representing the record's content.

        Excludes record_id to focus strictly on semantic data payload leakage.
        """
        payload = {
            "data_type": str(record.data_type),
            "label": str(record.label),
            "metadata": record.metadata,
        }
        return json.dumps(payload, sort_keys=True, default=str)

    def evaluate(
        self,
        synthetic_records: Sequence[Any],
        reference_records: Optional[Sequence[Any]] = None,
    ) -> PrivacyReport:
        """Perform privacy evaluation on synthetic records and optional reference data.

        Args:
            synthetic_records: Synthetic records to evaluate.
            reference_records: Optional reference/real dataset to check for memorization leakage.

        Returns:
            A PrivacyReport containing findings, metrics, and a privacy score.

        Raises:
            ValueError: If synthetic_records is empty or contains non-SyntheticRecord items.
        """
        if synthetic_records is None or len(synthetic_records) == 0:
            raise ValueError("Synthetic dataset cannot be empty for privacy evaluation.")

        total_records = len(synthetic_records)
        warnings: List[str] = []

        # Validate types and check for internal duplicates & ID collisions
        seen_ids: Set[str] = set()
        seen_payloads: Set[str] = set()
        duplicate_id_count = 0
        duplicate_record_count = 0

        validated_synthetic: List[SyntheticRecord] = []
        for idx, rec in enumerate(synthetic_records):
            if not isinstance(rec, SyntheticRecord):
                raise ValueError(
                    f"Expected SyntheticRecord at index {idx}, got {type(rec).__name__}."
                )
            validated_synthetic.append(rec)

            # Check ID uniqueness
            if rec.record_id in seen_ids:
                duplicate_id_count += 1
            else:
                seen_ids.add(rec.record_id)

            # Check payload uniqueness (mode collapse / exact repetition)
            payload_str = self._canonical_payload(rec)
            if payload_str in seen_payloads:
                duplicate_record_count += 1
            else:
                seen_payloads.add(payload_str)

        if duplicate_id_count > 0:
            warnings.append(
                f"Detected {duplicate_id_count} duplicate record ID(s) within synthetic data."
            )

        if duplicate_record_count > 0:
            warnings.append(
                f"Detected {duplicate_record_count} duplicate payload record(s) within synthetic data."
            )

        # Check for exact matches against reference data (memorization / leakage)
        matching_reference_count = 0
        if reference_records:
            reference_payloads: Set[str] = set()
            for ref_idx, ref_rec in enumerate(reference_records):
                if not isinstance(ref_rec, SyntheticRecord):
                    raise ValueError(
                        f"Expected SyntheticRecord in reference data at index {ref_idx}, "
                        f"got {type(ref_rec).__name__}."
                    )
                reference_payloads.add(self._canonical_payload(ref_rec))

            for syn_rec in validated_synthetic:
                if self._canonical_payload(syn_rec) in reference_payloads:
                    matching_reference_count += 1

            if matching_reference_count > 0:
                warnings.append(
                    f"Detected {matching_reference_count} synthetic record(s) matching reference data "
                    "(potential training data memorization/leakage)."
                )

        # Calculate normalized privacy score: 1.0 is ideal, penalizing leakage and duplicates
        leakage_rate = matching_reference_count / total_records
        duplicate_rate = duplicate_record_count / total_records
        id_collision_rate = duplicate_id_count / total_records

        # Weighted penalty: leakage is critical (weight 0.6), duplicates (0.3), ID collisions (0.1)
        penalty = (0.6 * leakage_rate) + (0.3 * duplicate_rate) + (0.1 * id_collision_rate)
        privacy_score = max(0.0, min(1.0, round(1.0 - penalty, 4)))

        return PrivacyReport(
            total_records=total_records,
            duplicate_records=duplicate_record_count,
            duplicate_ids=duplicate_id_count,
            matching_reference_records=matching_reference_count,
            privacy_warnings=warnings,
            privacy_score=privacy_score,
        )
