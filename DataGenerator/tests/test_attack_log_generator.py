"""Tests for AttackLogGenerator."""

from datetime import datetime
import pytest

from dataforge.common.schemas import DataType, GenerationMethod, SyntheticRecord
from dataforge.generators.attack_logs.generator import AttackLogGenerator


class TestAttackLogGenerator:
    """Test suite for AttackLogGenerator functionality and safety constraints."""

    def test_generator_initialization(self) -> None:
        """Generator should initialize with ATTACK_LOGS DataType and RULE_BASED method."""
        generator = AttackLogGenerator()
        assert generator.data_type == DataType.ATTACK_LOGS
        assert generator.generation_method == GenerationMethod.RULE_BASED

    def test_generate_default_record(self) -> None:
        """Calling generate without parameters returns a valid event log SyntheticRecord."""
        generator = AttackLogGenerator()
        record = generator.generate()

        assert isinstance(record, SyntheticRecord)
        assert record.data_type == DataType.ATTACK_LOGS
        assert record.generation_method == GenerationMethod.RULE_BASED
        assert record.label in ("normal", "suspicious", "malicious")

        # Required metadata fields
        meta = record.metadata
        for key in ("timestamp", "source_ip", "destination_ip", "event_type", "severity"):
            assert key in meta, f"Missing expected metadata key '{key}'"

    @pytest.mark.parametrize("target_label", ["normal", "suspicious", "malicious"])
    def test_generate_specific_labels_and_severities(self, target_label: str) -> None:
        """Generator produces requested label and severity matches security severity tier."""
        generator = AttackLogGenerator()
        record = generator.generate(label=target_label)

        assert record.label == target_label
        severity = record.metadata["severity"]

        if target_label == "normal":
            assert severity in ("INFO", "LOW")
        elif target_label == "suspicious":
            assert severity in ("LOW", "MEDIUM")
        elif target_label == "malicious":
            assert severity in ("HIGH", "CRITICAL")

    def test_invalid_label_raises_value_error(self) -> None:
        """Requesting an unsupported label raises ValueError."""
        generator = AttackLogGenerator()
        with pytest.raises(ValueError, match="Unsupported label"):
            generator.generate(label="unauthorized_label")

    def test_documentation_ips_only(self) -> None:
        """All source and destination IPs must use RFC 5737 documentation subnets."""
        generator = AttackLogGenerator(seed=42)
        records = generator.generate_batch(count=30)

        rfc_5737_prefixes = ("192.0.2.", "198.51.100.", "203.0.113.")
        for r in records:
            src = r.metadata["source_ip"]
            dst = r.metadata["destination_ip"]
            assert src.startswith(rfc_5737_prefixes), f"Non-documentation source IP: {src}"
            assert dst.startswith(rfc_5737_prefixes), f"Non-documentation destination IP: {dst}"

    def test_timestamp_is_valid_iso8601(self) -> None:
        """Generated timestamps must be valid ISO 8601 strings."""
        generator = AttackLogGenerator()
        record = generator.generate()
        ts_str = record.metadata["timestamp"]
        parsed = datetime.fromisoformat(ts_str)
        assert parsed is not None

    def test_generate_batch(self) -> None:
        """Batch generation produces correct count and valid records."""
        generator = AttackLogGenerator()
        records = generator.generate_batch(count=12)

        assert len(records) == 12
        assert all(isinstance(r, SyntheticRecord) for r in records)
        assert all(r.data_type == DataType.ATTACK_LOGS for r in records)

    def test_reproducibility_with_seed(self) -> None:
        """Generators with identical seeds produce identical event logs."""
        gen1 = AttackLogGenerator(seed=888)
        gen2 = AttackLogGenerator(seed=888)

        batch1 = gen1.generate_batch(count=5)
        batch2 = gen2.generate_batch(count=5)

        ips1 = [(r.metadata["source_ip"], r.metadata["event_type"]) for r in batch1]
        ips2 = [(r.metadata["source_ip"], r.metadata["event_type"]) for r in batch2]
        assert ips1 == ips2

    def test_different_seeds_produce_different_events(self) -> None:
        """Generators with different seeds produce distinct outputs."""
        gen1 = AttackLogGenerator(seed=12)
        gen2 = AttackLogGenerator(seed=34)

        batch1 = gen1.generate_batch(count=5)
        batch2 = gen2.generate_batch(count=5)

        ips1 = [r.metadata["source_ip"] for r in batch1]
        ips2 = [r.metadata["source_ip"] for r in batch2]
        assert ips1 != ips2

    def test_set_seed_resets_sequence(self) -> None:
        """Calling set_seed allows exact replay of logs."""
        generator = AttackLogGenerator(seed=333)
        run1 = [r.metadata["event_type"] for r in generator.generate_batch(count=5)]

        generator.set_seed(333)
        run2 = [r.metadata["event_type"] for r in generator.generate_batch(count=5)]
        assert run1 == run2
