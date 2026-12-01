"""Data validation module for DataForge.

Provides quality, schema, and consistency checks across generated synthetic datasets.
"""

from typing import Any, List, Optional, Sequence, Set, Tuple
from pydantic import BaseModel, Field

from dataforge.common.schemas import DataType, GenerationMethod, SyntheticRecord


class ValidationReport(BaseModel):
    """Structured report detailing synthetic dataset validation results.

    Attributes:
        total_records: Total number of records inspected.
        valid_records: Count of records meeting all validation criteria.
        invalid_records: Count of records failing one or more validation checks.
        errors: Detailed list of validation failures.
        warnings: Non-fatal quality or consistency notices.
    """

    total_records: int = 0
    valid_records: int = 0
    invalid_records: int = 0
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        """Return True if all records passed validation with zero errors."""
        return self.invalid_records == 0 and len(self.errors) == 0


class DataValidator:
    """Validator for synthetic records and datasets.

    Verifies schema compliance, non-empty fields, valid data types and generation
    methods, batch ID uniqueness, and quantitative metadata constraints like risk scores.
    """

    def validate_record(self, record: Any, index: Optional[int] = None) -> Tuple[bool, List[str], List[str]]:
        """Validate an individual synthetic record.

        Args:
            record: The record to inspect.
            index: Optional batch index for contextual error messages.

        Returns:
            Tuple of (is_valid: bool, errors: List[str], warnings: List[str]).
        """
        prefix = f"Record [{index}]: " if index is not None else "Record: "
        errors: List[str] = []
        warnings: List[str] = []

        # 1. Type validation
        if not isinstance(record, SyntheticRecord):
            errors.append(f"{prefix}Expected SyntheticRecord instance, got {type(record).__name__}.")
            return False, errors, warnings

        # 2. Required non-empty field checks
        if not record.record_id or not str(record.record_id).strip():
            errors.append(f"{prefix}record_id is empty or missing.")

        if record.label is None or (isinstance(record.label, str) and not record.label.strip()):
            errors.append(f"{prefix}label is empty or missing.")

        # 3. Enum member validation
        if not isinstance(record.data_type, DataType) and record.data_type not in DataType:
            errors.append(f"{prefix}Invalid data_type '{record.data_type}'. Must be one of {[t.value for t in DataType]}.")

        if not isinstance(record.generation_method, GenerationMethod) and record.generation_method not in GenerationMethod:
            errors.append(
                f"{prefix}Invalid generation_method '{record.generation_method}'. "
                f"Must be one of {[m.value for m in GenerationMethod]}."
            )

        # 4. Risk score metadata validation (if present)
        if isinstance(record.metadata, dict) and "risk_score" in record.metadata:
            score = record.metadata["risk_score"]
            if not isinstance(score, (int, float)) or isinstance(score, bool):
                errors.append(f"{prefix}risk_score must be a numeric float or int, got {type(score).__name__}.")
            elif score < 0.0 or score > 1.0:
                errors.append(f"{prefix}risk_score ({score}) out of valid range [0.0, 1.0].")

        is_valid = len(errors) == 0
        return is_valid, errors, warnings

    def validate_batch(self, records: Sequence[Any]) -> ValidationReport:
        """Validate a collection of synthetic records.

        Performs per-record checks and detects batch-level anomalies such as
        duplicate record IDs.

        Args:
            records: Sequence of records to validate.

        Returns:
            A ValidationReport summarizing findings.
        """
        report = ValidationReport(total_records=len(records))
        seen_ids: Set[str] = set()

        for idx, record in enumerate(records):
            is_valid, record_errors, record_warnings = self.validate_record(record, index=idx)

            # Check for duplicate IDs across batch
            if isinstance(record, SyntheticRecord) and record.record_id:
                if record.record_id in seen_ids:
                    record_errors.append(
                        f"Record [{idx}]: Duplicate record_id '{record.record_id}' detected."
                    )
                    is_valid = False
                else:
                    seen_ids.add(record.record_id)

            report.errors.extend(record_errors)
            report.warnings.extend(record_warnings)

            if is_valid:
                report.valid_records += 1
            else:
                report.invalid_records += 1

        return report
