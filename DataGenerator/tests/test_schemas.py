"""Tests for DataForge common schemas."""

import pytest
from pydantic import ValidationError

from dataforge.common.schemas import DataType, GenerationMethod, SyntheticRecord


class TestSyntheticRecord:
    """Test suite for SyntheticRecord validation and behavior."""

    @pytest.mark.parametrize(
        "data_type",
        [
            DataType.PHISHING,
            DataType.ATTACK_LOGS,
            DataType.CODE,
            DataType.USER_BEHAVIOR,
            "phishing",
            "attack_logs",
            "code",
            "user_behavior",
        ],
    )
    def test_valid_records_across_all_data_types(self, data_type: str) -> None:
        """SyntheticRecord should accept all supported data types as Enum or str."""
        record = SyntheticRecord(
            record_id="rec-001",
            data_type=data_type,
            label="malicious",
            generation_method=GenerationMethod.RULE_BASED,
        )
        assert record.record_id == "rec-001"
        assert record.data_type == data_type
        assert record.label == "malicious"
        assert record.generation_method == GenerationMethod.RULE_BASED
        assert record.metadata == {}

    @pytest.mark.parametrize(
        "method",
        [
            GenerationMethod.RULE_BASED,
            GenerationMethod.LLM,
            GenerationMethod.HYBRID,
            "rule_based",
            "llm",
            "hybrid",
        ],
    )
    def test_valid_generation_methods(self, method: str) -> None:
        """SyntheticRecord should accept all supported generation methods."""
        record = SyntheticRecord(
            record_id="rec-002",
            data_type=DataType.PHISHING,
            label="benign",
            generation_method=method,
        )
        assert record.generation_method == method

    def test_custom_metadata(self) -> None:
        """Custom metadata should be stored and accessible."""
        meta = {"seed": 42, "url_pattern": "typosquatting", "entropy": 3.8}
        record = SyntheticRecord(
            record_id="rec-003",
            data_type=DataType.PHISHING,
            label="phishing",
            generation_method="rule_based",
            metadata=meta,
        )
        assert record.metadata == meta
        assert record.metadata["seed"] == 42

    def test_integer_label_is_accepted(self) -> None:
        """Labels can be numeric (e.g. 0 for benign, 1 for attack)."""
        record = SyntheticRecord(
            record_id="rec-004",
            data_type=DataType.ATTACK_LOGS,
            label=1,
            generation_method="rule_based",
        )
        assert record.label == 1

    def test_invalid_data_type_raises_error(self) -> None:
        """Unsupported data types should raise a ValidationError."""
        with pytest.raises(ValidationError):
            SyntheticRecord(
                record_id="rec-005",
                data_type="unsupported_type",
                label="benign",
                generation_method="rule_based",
            )

    def test_invalid_generation_method_raises_error(self) -> None:
        """Unsupported generation methods should raise a ValidationError."""
        with pytest.raises(ValidationError):
            SyntheticRecord(
                record_id="rec-006",
                data_type=DataType.CODE,
                label="vulnerable",
                generation_method="magic_wand",
            )

    @pytest.mark.parametrize("empty_id", ["", "   "])
    def test_empty_record_id_raises_error(self, empty_id: str) -> None:
        """Blank or whitespace-only record_id should raise a ValidationError."""
        with pytest.raises(ValidationError):
            SyntheticRecord(
                record_id=empty_id,
                data_type=DataType.CODE,
                label="vulnerable",
                generation_method="rule_based",
            )

    @pytest.mark.parametrize("empty_label", ["", "   "])
    def test_empty_label_raises_error(self, empty_label: str) -> None:
        """Blank or whitespace-only label strings should raise a ValidationError."""
        with pytest.raises(ValidationError):
            SyntheticRecord(
                record_id="rec-007",
                data_type=DataType.USER_BEHAVIOR,
                label=empty_label,
                generation_method="hybrid",
            )

    def test_missing_required_fields_raises_error(self) -> None:
        """Missing required fields without defaults should raise a ValidationError."""
        with pytest.raises(ValidationError):
            SyntheticRecord(record_id="rec-008")  # type: ignore[call-arg]
