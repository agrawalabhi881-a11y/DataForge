"""Configuration management module for DataForge.

Defines Pydantic configuration schemas and YAML loader utilities for
standardizing synthetic data generation runs.
"""

from enum import Enum
from pathlib import Path
from typing import Any, Dict, Optional, Union
import yaml
from pydantic import BaseModel, Field, field_validator

from dataforge.common.schemas import DataType, GenerationMethod


class OutputFormat(str, Enum):
    """Supported export and storage formats for generated datasets."""

    JSON = "json"
    CSV = "csv"
    YAML = "yaml"


class DataForgeConfig(BaseModel):
    """Configuration model for DataForge generation pipelines.

    Attributes:
        data_type: Domain of synthetic data (phishing, attack_logs, code, user_behavior).
        count: Number of records to generate (must be >= 1).
        random_seed: Optional integer seed for reproducibility.
        generation_method: Engine method (rule_based, llm, hybrid).
        output_format: Export serialization format (json, csv, yaml).
    """

    data_type: DataType = Field(
        default=DataType.PHISHING,
        description="Target synthetic data domain",
    )
    count: int = Field(
        default=10,
        description="Number of records to generate",
    )
    random_seed: Optional[int] = Field(
        default=None,
        description="Optional seed for deterministic generation",
    )
    generation_method: GenerationMethod = Field(
        default=GenerationMethod.RULE_BASED,
        description="Method used for generation (rule_based, llm, hybrid)",
    )
    output_format: OutputFormat = Field(
        default=OutputFormat.JSON,
        description="Target output format for generated data",
    )

    @field_validator("count")
    @classmethod
    def validate_count(cls, value: int) -> int:
        """Ensure record count is strictly positive."""
        if value < 1:
            raise ValueError(f"count must be at least 1, got {value}.")
        return value


def load_config(filepath: Union[str, Path]) -> DataForgeConfig:
    """Load and validate a DataForgeConfig from a YAML file.

    Args:
        filepath: Path to the YAML configuration file.

    Returns:
        A validated DataForgeConfig instance.

    Raises:
        FileNotFoundError: If the specified file does not exist.
        ValueError: If the YAML content is not a dictionary or contains invalid settings.
    """
    path = Path(filepath)
    if not path.is_file():
        raise FileNotFoundError(f"Configuration file not found: {path.resolve()}")

    content = path.read_text(encoding="utf-8")
    try:
        data = yaml.safe_load(content)
    except yaml.YAMLError as exc:
        raise ValueError(f"Failed to parse YAML file '{path.name}': {exc}") from exc

    if data is None:
        data = {}

    if not isinstance(data, dict):
        raise ValueError(
            f"Invalid YAML structure in '{path.name}': expected dictionary/mapping, got {type(data).__name__}."
        )

    return DataForgeConfig(**data)
