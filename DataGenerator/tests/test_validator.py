"""Tests for DataValidator and ValidationReport."""

from typing import Any, List
import pytest

from dataforge.common.schemas import DataType, GenerationMethod, SyntheticRecord
from dataforge.engines.generation_engine import GenerationEngine
from dataforge.evaluation.validator import DataValidator, ValidationReport


class TestDataValidator:
    """Test suite for DataValidator checks and ValidationReport outputs."""

    def test_validate_empty_batch(self) -> None:
        """Validating an empty list returns a clean report with zero counts."""
        validator = DataValidator()
        report = validator.validate_batch([])

        assert isinstance(report, ValidationReport)
        assert report.total_records == 0
        assert report.valid_records == 0
        assert report.invalid_records == 0
        assert report.errors == []
        assert report.warnings == []
        assert report.is_valid is True

    def test_validate_batch_from_real_generators(self) -> None:
        """All records produced by DataForge generators should pass validation."""
        engine = GenerationEngine(seed=42)
        validator = DataValidator()

        # Generate a mixed batch across all four types
        records: List[SyntheticRecord] = []
        for d_type in DataType:
            records.extend(engine.generate(d_type, count=3))

        report = validator.validate_batch(records)

        assert report.total_records == 12
        assert report.valid_records == 12
        assert report.invalid_records == 0
        assert len(report.errors) == 0
        assert report.is_valid is True

    def test_detects_non_synthetic_record_types(self) -> None:
        """Non-SyntheticRecord objects in the batch must be flagged as invalid."""
        validator = DataValidator()
        batch = [
            {"record_id": "raw-01", "label": "benign"},
            "just_a_string_record",
            42,
        ]
        report = validator.validate_batch(batch)

        assert report.total_records == 3
        assert report.valid_records == 0
        assert report.invalid_records == 3
        assert len(report.errors) == 3
        assert report.is_valid is False
        assert all("Expected SyntheticRecord" in err for err in report.errors)

    def test_detects_duplicate_record_ids(self) -> None:
        """Duplicate record IDs within a batch are detected and flagged as errors."""
        validator = DataValidator()
        record1 = SyntheticRecord(
            record_id="duplicate-id-100",
            data_type=DataType.PHISHING,
            label="benign",
            generation_method=GenerationMethod.RULE_BASED,
        )
        record2 = SyntheticRecord(
            record_id="duplicate-id-100",  # Same ID!
            data_type=DataType.PHISHING,
            label="malicious",
            generation_method=GenerationMethod.RULE_BASED,
        )
        report = validator.validate_batch([record1, record2])

        assert report.total_records == 2
        assert report.valid_records == 1
        assert report.invalid_records == 1
        assert report.is_valid is False
        assert any("Duplicate record_id 'duplicate-id-100'" in err for err in report.errors)

    @pytest.mark.parametrize("valid_score", [0.0, 0.25, 0.5, 0.99, 1.0])
    def test_accepts_valid_risk_scores(self, valid_score: float) -> None:
        """Risk scores within [0.0, 1.0] pass validation."""
        validator = DataValidator()
        record = SyntheticRecord(
            record_id="score-test-01",
            data_type=DataType.USER_BEHAVIOR,
            label="normal",
            generation_method=GenerationMethod.RULE_BASED,
            metadata={"risk_score": valid_score},
        )
        report = validator.validate_batch([record])
        assert report.is_valid is True
        assert report.valid_records == 1

    @pytest.mark.parametrize("invalid_score", [-0.01, -1.0, 1.01, 2.5, "0.5", True])
    def test_rejects_invalid_risk_scores(self, invalid_score: Any) -> None:
        """Risk scores outside [0.0, 1.0] or non-numeric types are flagged as errors."""
        validator = DataValidator()
        record = SyntheticRecord(
            record_id="score-test-02",
            data_type=DataType.ATTACK_LOGS,
            label="suspicious",
            generation_method=GenerationMethod.RULE_BASED,
            metadata={"risk_score": invalid_score},
        )
        report = validator.validate_batch([record])
        assert report.is_valid is False
        assert report.invalid_records == 1
        assert any("risk_score" in err for err in report.errors)

    def test_records_without_risk_score_pass(self) -> None:
        """Records without risk_score in metadata (e.g. code samples) pass validation."""
        validator = DataValidator()
        record = SyntheticRecord(
            record_id="code-no-risk",
            data_type=DataType.CODE,
            label="secure",
            generation_method=GenerationMethod.RULE_BASED,
            metadata={"programming_language": "python"},
        )
        report = validator.validate_batch([record])
        assert report.is_valid is True
        assert report.valid_records == 1
