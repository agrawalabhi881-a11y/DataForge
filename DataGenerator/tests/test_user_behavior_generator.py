"""Tests for UserBehaviorGenerator."""

from datetime import datetime
import pytest

from dataforge.common.schemas import DataType, GenerationMethod, SyntheticRecord
from dataforge.generators.user_behavior.generator import UserBehaviorGenerator


class TestUserBehaviorGenerator:
    """Test suite for UserBehaviorGenerator functionality and safety constraints."""

    def test_generator_initialization(self) -> None:
        """Generator should initialize with USER_BEHAVIOR DataType and RULE_BASED method."""
        generator = UserBehaviorGenerator()
        assert generator.data_type == DataType.USER_BEHAVIOR
        assert generator.generation_method == GenerationMethod.RULE_BASED

    def test_generate_default_record(self) -> None:
        """Calling generate without parameters returns a valid SyntheticRecord."""
        generator = UserBehaviorGenerator()
        record = generator.generate()

        assert isinstance(record, SyntheticRecord)
        assert record.data_type == DataType.USER_BEHAVIOR
        assert record.generation_method == GenerationMethod.RULE_BASED
        assert record.label in ("normal", "suspicious", "malicious")

        # Required metadata fields
        meta = record.metadata
        for key in ("user_id", "timestamp", "action", "resource", "source_ip", "session_id", "risk_score"):
            assert key in meta, f"Missing expected metadata key '{key}'"

    @pytest.mark.parametrize("target_label", ["normal", "suspicious", "malicious"])
    def test_generate_specific_labels_and_risk_scores(self, target_label: str) -> None:
        """Generator produces requested label and risk score aligns with behavioral threat tier."""
        generator = UserBehaviorGenerator()
        record = generator.generate(label=target_label)

        assert record.label == target_label
        score = record.metadata["risk_score"]

        if target_label == "normal":
            assert 0.0 <= score <= 0.20
        elif target_label == "suspicious":
            assert 0.35 <= score <= 0.70
        elif target_label == "malicious":
            assert 0.75 <= score <= 1.00

    def test_invalid_label_raises_value_error(self) -> None:
        """Unsupported label raises ValueError."""
        generator = UserBehaviorGenerator()
        with pytest.raises(ValueError, match="Unsupported label"):
            generator.generate(label="unauthorized_label")

    def test_documentation_ips_only(self) -> None:
        """All source IPs must use RFC 5737 documentation subnets."""
        generator = UserBehaviorGenerator(seed=42)
        records = generator.generate_batch(count=30)

        rfc_5737_prefixes = ("192.0.2.", "198.51.100.", "203.0.113.")
        for r in records:
            src = r.metadata["source_ip"]
            assert src.startswith(rfc_5737_prefixes), f"Non-documentation source IP: {src}"

    def test_fictional_user_ids(self) -> None:
        """All user IDs must come from fictional user identity pool."""
        generator = UserBehaviorGenerator(seed=10)
        records = generator.generate_batch(count=20)

        for r in records:
            assert r.metadata["user_id"] in UserBehaviorGenerator.FICTIONAL_USERS

    def test_timestamp_is_valid_iso8601(self) -> None:
        """Generated timestamps must be valid ISO 8601 format."""
        generator = UserBehaviorGenerator()
        record = generator.generate()
        parsed = datetime.fromisoformat(record.metadata["timestamp"])
        assert parsed is not None

    def test_generate_batch(self) -> None:
        """Batch generation produces correct count and valid records."""
        generator = UserBehaviorGenerator()
        records = generator.generate_batch(count=12)

        assert len(records) == 12
        assert all(isinstance(r, SyntheticRecord) for r in records)
        assert all(r.data_type == DataType.USER_BEHAVIOR for r in records)

    def test_reproducibility_with_seed(self) -> None:
        """Generators with identical seeds produce identical telemetry sequences."""
        gen1 = UserBehaviorGenerator(seed=654)
        gen2 = UserBehaviorGenerator(seed=654)

        batch1 = gen1.generate_batch(count=5)
        batch2 = gen2.generate_batch(count=5)

        tuples1 = [(r.metadata["user_id"], r.metadata["action"]) for r in batch1]
        tuples2 = [(r.metadata["user_id"], r.metadata["action"]) for r in batch2]
        assert tuples1 == tuples2

    def test_different_seeds_produce_different_events(self) -> None:
        """Generators with different seeds produce distinct outputs."""
        gen1 = UserBehaviorGenerator(seed=11)
        gen2 = UserBehaviorGenerator(seed=22)

        batch1 = gen1.generate_batch(count=5)
        batch2 = gen2.generate_batch(count=5)

        ips1 = [r.metadata["source_ip"] for r in batch1]
        ips2 = [r.metadata["source_ip"] for r in batch2]
        assert ips1 != ips2

    def test_set_seed_resets_sequence(self) -> None:
        """Calling set_seed allows exact replay of telemetry."""
        generator = UserBehaviorGenerator(seed=444)
        run1 = [r.metadata["action"] for r in generator.generate_batch(count=5)]

        generator.set_seed(444)
        run2 = [r.metadata["action"] for r in generator.generate_batch(count=5)]
        assert run1 == run2
