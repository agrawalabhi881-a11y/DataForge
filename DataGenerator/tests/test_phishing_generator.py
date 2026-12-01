"""Tests for PhishingGenerator."""

import pytest

from dataforge.common.schemas import DataType, GenerationMethod, SyntheticRecord
from dataforge.generators.phishing.generator import PhishingGenerator


class TestPhishingGenerator:
    """Test suite for PhishingGenerator functionality and constraints."""

    def test_generator_initialization(self) -> None:
        """Generator should initialize with phishing DataType and rule_based GenerationMethod."""
        generator = PhishingGenerator()
        assert generator.data_type == DataType.PHISHING
        assert generator.generation_method == GenerationMethod.RULE_BASED

    def test_generate_default_record(self) -> None:
        """Calling generate without arguments returns a valid SyntheticRecord."""
        generator = PhishingGenerator()
        record = generator.generate()

        assert isinstance(record, SyntheticRecord)
        assert record.data_type == DataType.PHISHING
        assert record.generation_method == GenerationMethod.RULE_BASED
        assert record.label in ("benign", "suspicious", "malicious")
        assert "url" in record.metadata
        assert record.metadata["url"].startswith(("http://", "https://"))

    @pytest.mark.parametrize("target_label", ["benign", "suspicious", "malicious"])
    def test_generate_specific_labels(self, target_label: str) -> None:
        """Generator should accurately produce records for requested labels."""
        generator = PhishingGenerator()
        record = generator.generate(label=target_label)

        assert record.label == target_label
        assert "risk_score" in record.metadata
        score = record.metadata["risk_score"]

        if target_label == "benign":
            assert 0.0 <= score <= 0.20
        elif target_label == "suspicious":
            assert 0.35 <= score <= 0.70
        elif target_label == "malicious":
            assert 0.75 <= score <= 1.0

    def test_invalid_label_raises_value_error(self) -> None:
        """Requesting an unsupported label raises ValueError."""
        generator = PhishingGenerator()
        with pytest.raises(ValueError, match="Unsupported label"):
            generator.generate(label="ransomware")

    def test_fictional_and_reserved_domains_only(self) -> None:
        """All generated URLs must only use RFC-reserved or fictional example domains."""
        generator = PhishingGenerator(seed=123)
        records = generator.generate_batch(count=30)

        safe_tokens = ["example.com", "example.org", "example.net", ".test"]
        for r in records:
            url = r.metadata["url"]
            assert any(token in url for token in safe_tokens), f"Potentially non-fictional URL: {url}"

    def test_generate_batch(self) -> None:
        """Batch generation creates the requested number of valid records."""
        generator = PhishingGenerator()
        records = generator.generate_batch(count=15)

        assert len(records) == 15
        assert all(isinstance(r, SyntheticRecord) for r in records)
        assert all(r.data_type == DataType.PHISHING for r in records)

    def test_reproducibility_with_seed(self) -> None:
        """Generators with identical seeds produce identical URLs."""
        gen1 = PhishingGenerator(seed=999)
        gen2 = PhishingGenerator(seed=999)

        batch1 = gen1.generate_batch(count=5)
        batch2 = gen2.generate_batch(count=5)

        urls1 = [r.metadata["url"] for r in batch1]
        urls2 = [r.metadata["url"] for r in batch2]
        assert urls1 == urls2

    def test_different_seeds_produce_different_urls(self) -> None:
        """Generators with different seeds produce distinct outputs."""
        gen1 = PhishingGenerator(seed=111)
        gen2 = PhishingGenerator(seed=222)

        urls1 = [r.metadata["url"] for r in gen1.generate_batch(count=5)]
        urls2 = [r.metadata["url"] for r in gen2.generate_batch(count=5)]
        assert urls1 != urls2

    def test_set_seed_resets_reproducible_sequence(self) -> None:
        """Calling set_seed allows exact replay of generated records."""
        generator = PhishingGenerator(seed=555)
        first_run = [r.metadata["url"] for r in generator.generate_batch(count=4)]

        generator.set_seed(555)
        second_run = [r.metadata["url"] for r in generator.generate_batch(count=4)]
        assert first_run == second_run
