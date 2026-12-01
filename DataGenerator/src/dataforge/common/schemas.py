"""Common data schemas for DataForge.

Defines the core Pydantic models for synthetic records and supported data types.
"""

from enum import Enum
from typing import Any, Dict, Union
from pydantic import BaseModel, Field, field_validator


class DataType(str, Enum):
    """Supported cybersecurity synthetic data domains."""

    PHISHING = "phishing"
    ATTACK_LOGS = "attack_logs"
    CODE = "code"
    USER_BEHAVIOR = "user_behavior"


class GenerationMethod(str, Enum):
    """Supported generation engine methods."""

    RULE_BASED = "rule_based"
    LLM = "llm"
    HYBRID = "hybrid"


class SyntheticRecord(BaseModel):
    """Unified schema representing a single synthetic record in DataForge.

    Attributes:
        record_id: Unique identifier for the record.
        data_type: Domain type (phishing, attack_logs, code, user_behavior).
        label: Target label (e.g. 'benign', 'malicious', 0, 1).
        generation_method: Engine method used to create this record.
        metadata: Key-value dictionary containing contextual info (prompts, seeds, etc.).
    """

    record_id: str = Field(..., description="Unique record identifier")
    data_type: DataType = Field(..., description="Domain of synthetic data")
    label: Union[str, int] = Field(..., description="Target label for ML tasks")
    generation_method: GenerationMethod = Field(..., description="Method used to generate this record")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Metadata and generation parameters")

    @field_validator("record_id")
    @classmethod
    def validate_record_id(cls, value: str) -> str:
        """Ensure record_id is not empty or pure whitespace."""
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("record_id must not be empty or whitespace only")
        return cleaned

    @field_validator("label")
    @classmethod
    def validate_label(cls, value: Union[str, int]) -> Union[str, int]:
        """Ensure string labels are not blank."""
        if isinstance(value, str):
            cleaned = value.strip()
            if not cleaned:
                raise ValueError("label must not be empty or whitespace only")
            return cleaned
        return value
