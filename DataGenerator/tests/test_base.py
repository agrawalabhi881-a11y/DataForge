"""Tests for DataForge BaseGenerator abstract base class."""

from typing import Any
import pytest

from dataforge.common.base import BaseGenerator
from dataforge.common.schemas import DataType, GenerationMethod, SyntheticRecord


class DummyGenerator(BaseGenerator):
    """Minimal concrete generator implementation for testing BaseGenerator."""

    def __init__(
        self,
        data_type: DataType = DataType.PHISHING,
        generation_method: GenerationMethod = GenerationMethod.RULE_BASED,
        seed: int = None,
    ) -> None:
        super().__init__(data_type=data_type, generation_method=generation_method, seed=seed)
        self.counter = 0

    def generate(self, **kwargs: Any) -> SyntheticRecord:
        self.counter += 1
        random_val = self.rng.randint(100, 999)
        return SyntheticRecord(
            record_id=f"rec-{self.counter}",
            data_type=self.data_type,
            label=kwargs.get("label", "benign"),
            generation_method=self.generation_method,
            metadata={"random_val": random_val, "seed": self.seed},
        )


class BadGenerator(BaseGenerator):
    """Generator that violates contract by returning a string instead of SyntheticRecord."""

    def generate(self, **kwargs: Any) -> Any:
        return "not-a-synthetic-record"


class TestBaseGenerator:
    """Test suite for BaseGenerator functionality and contracts."""

    def test_cannot_instantiate_abstract_class(self) -> None:
        """BaseGenerator cannot be instantiated directly without implementing generate()."""
        with pytest.raises(TypeError):
            BaseGenerator(data_type=DataType.PHISHING)  # type: ignore[abstract]

    def test_unimplemented_subclass_cannot_be_instantiated(self) -> None:
        """A subclass without generate() cannot be instantiated."""
        class IncompleteGenerator(BaseGenerator):
            pass

        with pytest.raises(TypeError):
            IncompleteGenerator(data_type=DataType.PHISHING)  # type: ignore[abstract]

    def test_generate_single_record(self) -> None:
        """A concrete generator produces a valid SyntheticRecord."""
        gen = DummyGenerator(data_type=DataType.PHISHING, seed=42)
        record = gen.generate(label="malicious")

        assert isinstance(record, SyntheticRecord)
        assert record.record_id == "rec-1"
        assert record.data_type == DataType.PHISHING
        assert record.label == "malicious"
        assert record.generation_method == GenerationMethod.RULE_BASED
        assert "random_val" in record.metadata

    def test_generate_batch_success(self) -> None:
        """generate_batch produces the requested number of valid SyntheticRecord instances."""
        gen = DummyGenerator(data_type=DataType.CODE)
        records = gen.generate_batch(count=5, label="secure")

        assert len(records) == 5
        assert all(isinstance(r, SyntheticRecord) for r in records)
        assert all(r.label == "secure" for r in records)
        assert [r.record_id for r in records] == [f"rec-{i}" for i in range(1, 6)]

    @pytest.mark.parametrize("invalid_count", [0, -1, -10])
    def test_generate_batch_invalid_count_raises_error(self, invalid_count: int) -> None:
        """generate_batch must reject counts less than 1."""
        gen = DummyGenerator()
        with pytest.raises(ValueError, match="Batch count must be at least 1"):
            gen.generate_batch(count=invalid_count)

    def test_generate_batch_enforces_synthetic_record_type(self) -> None:
        """generate_batch raises TypeError if generate() returns a non-SyntheticRecord."""
        gen = BadGenerator(data_type=DataType.ATTACK_LOGS)
        with pytest.raises(TypeError, match="Expected generate\\(\\) to return SyntheticRecord"):
            gen.generate_batch(count=2)

    def test_reproducibility_with_seed(self) -> None:
        """Two generators with identical seeds produce identical random sequences."""
        gen1 = DummyGenerator(seed=12345)
        gen2 = DummyGenerator(seed=12345)

        batch1 = gen1.generate_batch(count=3)
        batch2 = gen2.generate_batch(count=3)

        vals1 = [r.metadata["random_val"] for r in batch1]
        vals2 = [r.metadata["random_val"] for r in batch2]

        assert vals1 == vals2

    def test_different_seeds_produce_different_sequences(self) -> None:
        """Two generators with different seeds produce different outputs."""
        gen1 = DummyGenerator(seed=111)
        gen2 = DummyGenerator(seed=999)

        batch1 = gen1.generate_batch(count=5)
        batch2 = gen2.generate_batch(count=5)

        vals1 = [r.metadata["random_val"] for r in batch1]
        vals2 = [r.metadata["random_val"] for r in batch2]

        assert vals1 != vals2

    def test_set_seed_resets_reproducibility(self) -> None:
        """Calling set_seed allows reproducing the exact same sequence again."""
        gen = DummyGenerator(seed=777)
        first_run = [r.metadata["random_val"] for r in gen.generate_batch(count=3)]

        gen.set_seed(777)
        second_run = [r.metadata["random_val"] for r in gen.generate_batch(count=3)]

        assert first_run == second_run
