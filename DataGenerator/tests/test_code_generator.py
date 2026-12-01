"""Tests for CodeGenerator."""

import pytest

from dataforge.common.schemas import DataType, GenerationMethod, SyntheticRecord
from dataforge.generators.code.generator import CodeGenerator


class TestCodeGenerator:
    """Test suite for CodeGenerator functionality and constraints."""

    def test_generator_initialization(self) -> None:
        """Generator should initialize with CODE DataType and RULE_BASED method."""
        generator = CodeGenerator()
        assert generator.data_type == DataType.CODE
        assert generator.generation_method == GenerationMethod.RULE_BASED

    def test_generate_default_record(self) -> None:
        """Calling generate without arguments returns a valid SyntheticRecord."""
        generator = CodeGenerator()
        record = generator.generate()

        assert isinstance(record, SyntheticRecord)
        assert record.data_type == DataType.CODE
        assert record.generation_method == GenerationMethod.RULE_BASED
        assert record.label in ("vulnerable", "secure")

        meta = record.metadata
        for key in ("vulnerability_type", "programming_language", "code_sample", "security_explanation"):
            assert key in meta, f"Missing expected metadata key '{key}'"

        assert meta["programming_language"] == "python"
        assert isinstance(meta["code_sample"], str)
        assert len(meta["code_sample"]) > 20
        assert len(meta["security_explanation"]) > 10

    @pytest.mark.parametrize("target_label", ["vulnerable", "secure"])
    def test_generate_specific_labels(self, target_label: str) -> None:
        """Generator accurately assigns requested label and matching code pattern."""
        generator = CodeGenerator()
        record = generator.generate(label=target_label)

        assert record.label == target_label
        code = record.metadata["code_sample"]

        if target_label == "vulnerable":
            assert "INSECURE" in code
        else:
            assert "SECURE" in code

    def test_sql_injection_examples_generated(self) -> None:
        """Generator can produce SQL injection vulnerable vs parameterized secure samples."""
        generator = CodeGenerator(seed=123)

        vuln_record = generator.generate(label="vulnerable", vulnerability_type="sql_injection")
        assert vuln_record.metadata["vulnerability_type"] == "sql_injection"
        assert "SELECT" in vuln_record.metadata["code_sample"]
        assert "INSECURE" in vuln_record.metadata["code_sample"]

        sec_record = generator.generate(label="secure", vulnerability_type="sql_injection")
        assert sec_record.metadata["vulnerability_type"] == "sql_injection"
        assert "%s" in sec_record.metadata["code_sample"]
        assert "SECURE" in sec_record.metadata["code_sample"]

    def test_unsafe_input_handling_examples_generated(self) -> None:
        """Generator can produce unsafe input handling vs validated secure samples."""
        generator = CodeGenerator(seed=456)

        vuln_record = generator.generate(label="vulnerable", vulnerability_type="unsafe_input_handling")
        assert vuln_record.metadata["vulnerability_type"] == "unsafe_input_handling"

        sec_record = generator.generate(label="secure", vulnerability_type="unsafe_input_handling")
        assert sec_record.metadata["vulnerability_type"] == "unsafe_input_handling"

    def test_invalid_label_raises_value_error(self) -> None:
        """Unsupported label raises ValueError."""
        generator = CodeGenerator()
        with pytest.raises(ValueError, match="Unsupported label"):
            generator.generate(label="malware")

    def test_invalid_vulnerability_type_raises_value_error(self) -> None:
        """Unsupported vulnerability type raises ValueError."""
        generator = CodeGenerator()
        with pytest.raises(ValueError, match="Unsupported vulnerability_type"):
            generator.generate(vulnerability_type="buffer_overflow_c")

    def test_generate_batch(self) -> None:
        """Batch generation produces correct number of valid SyntheticRecord instances."""
        generator = CodeGenerator()
        records = generator.generate_batch(count=10)

        assert len(records) == 10
        assert all(isinstance(r, SyntheticRecord) for r in records)
        assert all(r.data_type == DataType.CODE for r in records)

    def test_reproducibility_with_seed(self) -> None:
        """Generators with identical seeds produce identical code samples."""
        gen1 = CodeGenerator(seed=777)
        gen2 = CodeGenerator(seed=777)

        batch1 = gen1.generate_batch(count=4)
        batch2 = gen2.generate_batch(count=4)

        codes1 = [r.metadata["code_sample"] for r in batch1]
        codes2 = [r.metadata["code_sample"] for r in batch2]
        assert codes1 == codes2

    def test_set_seed_resets_sequence(self) -> None:
        """Calling set_seed allows exact replay of generated code samples."""
        generator = CodeGenerator(seed=999)
        run1 = [r.metadata["code_sample"] for r in generator.generate_batch(count=4)]

        generator.set_seed(999)
        run2 = [r.metadata["code_sample"] for r in generator.generate_batch(count=4)]
        assert run1 == run2
