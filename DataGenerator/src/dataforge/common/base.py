"""Abstract base class for all synthetic data generators in DataForge."""

from abc import ABC, abstractmethod
import random
from typing import Any, List, Optional, Union

from dataforge.common.schemas import DataType, GenerationMethod, SyntheticRecord


class BaseGenerator(ABC):
    """Abstract base class for all DataForge synthetic data generators.

    Provides common functionality for seed management, batch generation,
    and contract enforcement via SyntheticRecord. Subclasses must implement
    the `generate()` method.
    """

    def __init__(
        self,
        data_type: Union[DataType, str],
        generation_method: Union[GenerationMethod, str] = GenerationMethod.RULE_BASED,
        seed: Optional[int] = None,
    ) -> None:
        """Initialize the base generator.

        Args:
            data_type: Domain of data (phishing, attack_logs, code, user_behavior).
            generation_method: Generation method (rule_based, llm, hybrid).
            seed: Optional integer seed for reproducible random generation.
        """
        self.data_type = DataType(data_type)
        self.generation_method = GenerationMethod(generation_method)
        self.seed = seed
        self.rng = random.Random(seed)

    def set_seed(self, seed: Optional[int]) -> None:
        """Set or reset the random seed for reproducible generation.

        Args:
            seed: Integer seed, or None for non-deterministic behavior.
        """
        self.seed = seed
        self.rng = random.Random(seed)

    @abstractmethod
    def generate(self, **kwargs: Any) -> SyntheticRecord:
        """Generate a single SyntheticRecord.

        Must be implemented by concrete generator subclasses.

        Args:
            **kwargs: Domain-specific generation arguments.

        Returns:
            A validated SyntheticRecord instance.
        """
        raise NotImplementedError

    def generate_batch(self, count: int, **kwargs: Any) -> List[SyntheticRecord]:
        """Generate multiple SyntheticRecord instances.

        Args:
            count: Number of records to generate (must be >= 1).
            **kwargs: Arguments forwarded to `generate()`.

        Returns:
            A list containing `count` validated SyntheticRecord instances.

        Raises:
            ValueError: If count is less than 1.
            TypeError: If generate() does not return a SyntheticRecord.
        """
        if count < 1:
            raise ValueError("Batch count must be at least 1.")

        records: List[SyntheticRecord] = []
        for _ in range(count):
            record = self.generate(**kwargs)
            if not isinstance(record, SyntheticRecord):
                raise TypeError(
                    f"Expected generate() to return SyntheticRecord, got {type(record).__name__}"
                )
            records.append(record)

        return records
