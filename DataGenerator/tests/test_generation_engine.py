"""Tests for GenerationEngine."""

from typing import Any
import pytest

from dataforge.common.base import BaseGenerator
from dataforge.common.schemas import DataType, GenerationMethod, SyntheticRecord
from dataforge.engines.generation_engine import GenerationEngine
from dataforge.generators.attack_logs import AttackLogGenerator
from dataforge.generators.code import CodeGenerator
from dataforge.generators.phishing import PhishingGenerator
from dataforge.generators.user_behavior import UserBehaviorGenerator


class MockCustomGenerator(BaseGenerator):
    """Custom generator to test engine extensibility."""

    def __init__(self) -> None:
        super().__init__(data_type=DataType.PHISHING, generation_method=GenerationMethod.HYBRID)

    def generate(self, **kwargs: Any) -> SyntheticRecord:
        return SyntheticRecord(
            record_id="custom-01",
            data_type=self.data_type,
            label="custom_label",
            generation_method=self.generation_method,
            metadata={"custom": True},
        )


class TestGenerationEngine:
    """Test suite for GenerationEngine coordination, routing, and batching."""

    def test_engine_initializes_with_all_core_generators(self) -> None:
        """GenerationEngine automatically registers all four core generators."""
        engine = GenerationEngine()
        assert isinstance(engine.get_generator(DataType.PHISHING), PhishingGenerator)
        assert isinstance(engine.get_generator(DataType.ATTACK_LOGS), AttackLogGenerator)
        assert isinstance(engine.get_generator(DataType.CODE), CodeGenerator)
        assert isinstance(engine.get_generator(DataType.USER_BEHAVIOR), UserBehaviorGenerator)

    @pytest.mark.parametrize(
        "type_input,expected_class",
        [
            (DataType.PHISHING, PhishingGenerator),
            ("phishing", PhishingGenerator),
            (DataType.ATTACK_LOGS, AttackLogGenerator),
            ("attack_logs", AttackLogGenerator),
            (DataType.CODE, CodeGenerator),
            ("code", CodeGenerator),
            (DataType.USER_BEHAVIOR, UserBehaviorGenerator),
            ("user_behavior", UserBehaviorGenerator),
        ],
    )
    def test_get_generator_accepts_enum_and_string(self, type_input: Any, expected_class: type) -> None:
        """get_generator resolves both DataType enums and string equivalents."""
        engine = GenerationEngine()
        generator = engine.get_generator(type_input)
        assert isinstance(generator, expected_class)

    def test_get_generator_invalid_type_raises_value_error(self) -> None:
        """Unsupported data type strings raise ValueError with helpful message."""
        engine = GenerationEngine()
        with pytest.raises(ValueError, match="Unsupported data type 'network_pcap'"):
            engine.get_generator("network_pcap")

    @pytest.mark.parametrize(
        "data_type",
        [
            DataType.PHISHING,
            DataType.ATTACK_LOGS,
            DataType.CODE,
            DataType.USER_BEHAVIOR,
        ],
    )
    def test_generate_across_all_data_types(self, data_type: DataType) -> None:
        """Engine successfully generates records for all supported DataTypes."""
        engine = GenerationEngine(seed=42)
        records = engine.generate(data_type=data_type, count=3)

        assert len(records) == 3
        assert all(isinstance(r, SyntheticRecord) for r in records)
        assert all(r.data_type == data_type for r in records)

    def test_generate_single_record(self) -> None:
        """generate_single returns exactly one valid SyntheticRecord."""
        engine = GenerationEngine()
        record = engine.generate_single(DataType.PHISHING, label="benign")

        assert isinstance(record, SyntheticRecord)
        assert record.data_type == DataType.PHISHING
        assert record.label == "benign"

    @pytest.mark.parametrize("invalid_count", [0, -1, -10])
    def test_generate_invalid_count_raises_value_error(self, invalid_count: int) -> None:
        """generate rejects counts less than 1."""
        engine = GenerationEngine()
        with pytest.raises(ValueError, match="Record count must be at least 1"):
            engine.generate(DataType.CODE, count=invalid_count)

    def test_kwargs_forwarding_to_generators(self) -> None:
        """Parameters like label are forwarded down to the underlying generator."""
        engine = GenerationEngine()
        records = engine.generate(DataType.CODE, count=3, label="vulnerable")

        assert len(records) == 3
        assert all(r.label == "vulnerable" for r in records)

    def test_reproducibility_with_seed(self) -> None:
        """Engines with identical seeds produce identical batches across generators."""
        engine1 = GenerationEngine(seed=12345)
        engine2 = GenerationEngine(seed=12345)

        batch1 = engine1.generate(DataType.PHISHING, count=4)
        batch2 = engine2.generate(DataType.PHISHING, count=4)

        urls1 = [r.metadata["url"] for r in batch1]
        urls2 = [r.metadata["url"] for r in batch2]
        assert urls1 == urls2

    def test_set_seed_updates_all_managed_generators(self) -> None:
        """Calling set_seed updates the random seed across all managed generators."""
        engine = GenerationEngine(seed=999)
        first_run = [r.metadata["url"] for r in engine.generate(DataType.PHISHING, count=3)]

        engine.set_seed(999)
        second_run = [r.metadata["url"] for r in engine.generate(DataType.PHISHING, count=3)]
        assert first_run == second_run

    def test_register_generator_custom_extension(self) -> None:
        """Engine supports registering custom or alternative generators."""
        engine = GenerationEngine()
        custom_gen = MockCustomGenerator()
        engine.register_generator(DataType.PHISHING, custom_gen)

        record = engine.generate_single(DataType.PHISHING)
        assert record.record_id == "custom-01"
        assert record.generation_method == GenerationMethod.HYBRID
        assert record.metadata.get("custom") is True

    def test_register_generator_rejects_invalid_type(self) -> None:
        """register_generator enforces that generator inherits from BaseGenerator."""
        engine = GenerationEngine()
        with pytest.raises(TypeError, match="Expected generator to be an instance of BaseGenerator"):
            engine.register_generator(DataType.PHISHING, "not-a-generator")  # type: ignore[arg-type]
