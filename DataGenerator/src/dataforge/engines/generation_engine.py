"""Unified generation engine for DataForge.

Coordinates and manages all synthetic data generators, routing requests
by DataType and managing seeds and batch generation.
"""

from typing import Any, Dict, List, Optional, Union

from dataforge.common.base import BaseGenerator
from dataforge.common.schemas import DataType, SyntheticRecord
from dataforge.generators.attack_logs import AttackLogGenerator
from dataforge.generators.code import CodeGenerator
from dataforge.generators.phishing import PhishingGenerator
from dataforge.generators.user_behavior import UserBehaviorGenerator


class GenerationEngine:
    """Central engine managing domain-specific synthetic data generators.

    Provides a unified interface to select generators by DataType, configure
    reproducibility seeds, and execute single or batch generation runs.
    """

    def __init__(self, seed: Optional[int] = None) -> None:
        """Initialize GenerationEngine and its managed generators.

        Args:
            seed: Optional random seed for reproducible generation.
        """
        self.seed = seed
        self._generators: Dict[DataType, BaseGenerator] = {}
        self._initialize_default_generators(seed)

    def _initialize_default_generators(self, seed: Optional[int]) -> None:
        """Register default rule-based generators for all core DataTypes."""
        self._generators = {
            DataType.PHISHING: PhishingGenerator(seed=seed),
            DataType.ATTACK_LOGS: AttackLogGenerator(seed=seed),
            DataType.CODE: CodeGenerator(seed=seed),
            DataType.USER_BEHAVIOR: UserBehaviorGenerator(seed=seed),
        }

    def register_generator(self, data_type: DataType, generator: BaseGenerator) -> None:
        """Register or replace a generator for a specific DataType.

        Enables plugging in custom, LLM-based, or hybrid generators.

        Args:
            data_type: The DataType handled by the generator.
            generator: An instance of BaseGenerator.

        Raises:
            TypeError: If generator is not an instance of BaseGenerator.
        """
        if not isinstance(generator, BaseGenerator):
            raise TypeError(
                f"Expected generator to be an instance of BaseGenerator, got {type(generator).__name__}"
            )
        self._generators[data_type] = generator

    def set_seed(self, seed: Optional[int]) -> None:
        """Set or update the random seed across all registered generators.

        Args:
            seed: Integer seed for reproducibility, or None for random behavior.
        """
        self.seed = seed
        for generator in self._generators.values():
            generator.set_seed(seed)

    def get_generator(self, data_type: Union[DataType, str]) -> BaseGenerator:
        """Retrieve the registered generator for the given DataType.

        Args:
            data_type: A DataType enum or string (e.g. 'phishing', 'code').

        Returns:
            The corresponding BaseGenerator instance.

        Raises:
            ValueError: If the data_type is unrecognized or has no registered generator.
        """
        try:
            resolved_type = DataType(data_type)
        except ValueError:
            valid_types = [t.value for t in DataType]
            raise ValueError(
                f"Unsupported data type '{data_type}'. Supported types: {valid_types}"
            )

        if resolved_type not in self._generators:
            raise ValueError(f"No generator registered for DataType '{resolved_type.value}'")

        return self._generators[resolved_type]

    def generate(
        self,
        data_type: Union[DataType, str],
        count: int = 1,
        **kwargs: Any,
    ) -> List[SyntheticRecord]:
        """Generate a requested number of SyntheticRecord instances.

        Args:
            data_type: Domain type to generate (e.g. DataType.PHISHING).
            count: Number of records to produce (must be >= 1).
            **kwargs: Additional parameters forwarded to the generator (e.g. label).

        Returns:
            List of generated SyntheticRecord instances.

        Raises:
            ValueError: If count < 1 or data_type is invalid.
        """
        if count < 1:
            raise ValueError(f"Record count must be at least 1, got {count}.")

        generator = self.get_generator(data_type)
        return generator.generate_batch(count=count, **kwargs)

    def generate_single(
        self,
        data_type: Union[DataType, str],
        **kwargs: Any,
    ) -> SyntheticRecord:
        """Generate a single SyntheticRecord.

        Args:
            data_type: Domain type to generate.
            **kwargs: Additional parameters forwarded to the generator.

        Returns:
            A single generated SyntheticRecord.
        """
        generator = self.get_generator(data_type)
        return generator.generate(**kwargs)
