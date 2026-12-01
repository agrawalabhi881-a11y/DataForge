"""Tests for DataForgeConfig and YAML configuration loader."""

from pathlib import Path
import pytest
from pydantic import ValidationError

from dataforge.common.config import DataForgeConfig, OutputFormat, load_config
from dataforge.common.schemas import DataType, GenerationMethod


class TestDataForgeConfig:
    """Test suite for DataForgeConfig validation, defaults, and loader."""

    def test_default_configuration(self) -> None:
        """Default configuration instantiates with expected baseline parameters."""
        config = DataForgeConfig()
        assert config.data_type == DataType.PHISHING
        assert config.count == 10
        assert config.random_seed is None
        assert config.generation_method == GenerationMethod.RULE_BASED
        assert config.output_format == OutputFormat.JSON

    def test_custom_configuration(self) -> None:
        """Custom configuration parameters are validated and assigned correctly."""
        config = DataForgeConfig(
            data_type="attack_logs",
            count=25,
            random_seed=777,
            generation_method="hybrid",
            output_format="csv",
        )
        assert config.data_type == DataType.ATTACK_LOGS
        assert config.count == 25
        assert config.random_seed == 777
        assert config.generation_method == GenerationMethod.HYBRID
        assert config.output_format == OutputFormat.CSV

    @pytest.mark.parametrize("invalid_count", [0, -1, -50])
    def test_count_must_be_at_least_one(self, invalid_count: int) -> None:
        """Counts less than 1 raise ValidationError."""
        with pytest.raises(ValidationError):
            DataForgeConfig(count=invalid_count)

    def test_invalid_data_type_raises_error(self) -> None:
        """Unrecognized data_type raises ValidationError."""
        with pytest.raises(ValidationError):
            DataForgeConfig(data_type="unsupported_domain")

    def test_invalid_generation_method_raises_error(self) -> None:
        """Unrecognized generation_method raises ValidationError."""
        with pytest.raises(ValidationError):
            DataForgeConfig(generation_method="magic_method")

    def test_invalid_output_format_raises_error(self) -> None:
        """Unrecognized output_format raises ValidationError."""
        with pytest.raises(ValidationError):
            DataForgeConfig(output_format="parquet_format")

    def test_load_default_yaml_file(self) -> None:
        """Loads configs/default.yaml successfully with expected settings."""
        default_yaml_path = Path("configs/default.yaml")
        assert default_yaml_path.exists(), "configs/default.yaml must exist"

        config = load_config(default_yaml_path)
        assert isinstance(config, DataForgeConfig)
        assert config.data_type == DataType.PHISHING
        assert config.count == 10
        assert config.random_seed == 42
        assert config.generation_method == GenerationMethod.RULE_BASED
        assert config.output_format == OutputFormat.JSON

    def test_load_custom_yaml_file(self, tmp_path: Path) -> None:
        """Loads a valid custom YAML file from disk."""
        custom_yaml = tmp_path / "custom.yaml"
        custom_yaml.write_text(
            "data_type: code\n"
            "count: 15\n"
            "random_seed: 99\n"
            "generation_method: rule_based\n"
            "output_format: yaml\n",
            encoding="utf-8",
        )

        config = load_config(custom_yaml)
        assert config.data_type == DataType.CODE
        assert config.count == 15
        assert config.random_seed == 99
        assert config.output_format == OutputFormat.YAML

    def test_load_nonexistent_file_raises_file_not_found(self) -> None:
        """Loading a non-existent YAML file raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError, match="Configuration file not found"):
            load_config("missing_dir/non_existent.yaml")

    def test_load_invalid_yaml_syntax_raises_value_error(self, tmp_path: Path) -> None:
        """Corrupted YAML syntax raises ValueError."""
        corrupted_yaml = tmp_path / "corrupted.yaml"
        corrupted_yaml.write_text("data_type: [unclosed list", encoding="utf-8")

        with pytest.raises(ValueError, match="Failed to parse YAML file"):
            load_config(corrupted_yaml)

    def test_load_non_dict_yaml_raises_value_error(self, tmp_path: Path) -> None:
        """YAML files containing non-dict structures (e.g. lists) raise ValueError."""
        list_yaml = tmp_path / "list.yaml"
        list_yaml.write_text("- item1\n- item2\n", encoding="utf-8")

        with pytest.raises(ValueError, match="expected dictionary/mapping"):
            load_config(list_yaml)

    def test_load_empty_yaml_returns_default_config(self, tmp_path: Path) -> None:
        """An empty YAML file evaluates cleanly to default DataForgeConfig."""
        empty_yaml = tmp_path / "empty.yaml"
        empty_yaml.write_text("", encoding="utf-8")

        config = load_config(empty_yaml)
        assert config == DataForgeConfig()
