"""Pipeline orchestration module for DataForge.

Coordinates the end-to-end lifecycle of synthetic cybersecurity data:
generation, schema/quality validation, privacy auditing, and provenance logging.
"""

from typing import Any, Dict, List, Optional, Sequence, Union
from pydantic import BaseModel, Field

from dataforge.common.config import DataForgeConfig
from dataforge.common.schemas import DataType, SyntheticRecord
from dataforge.engines.generation_engine import GenerationEngine
from dataforge.evaluation.privacy import PrivacyEvaluator, PrivacyReport
from dataforge.evaluation.validator import DataValidator, ValidationReport
from dataforge.provenance.tracker import ProvenanceTracker


class PipelineResult(BaseModel):
    """Encapsulates the complete output of an end-to-end DataForge pipeline execution.

    Attributes:
        data_type: Domain of data generated.
        requested_count: Number of records requested.
        records: List of validated synthetic records produced.
        validation_report: Results of data schema and quality checks.
        privacy_report: Results of duplicate and leakage evaluations.
        success: Boolean indicating overall run success (valid data with acceptable privacy).
        metadata: Execution parameters and pipeline telemetry.
    """

    data_type: str
    requested_count: int
    records: List[SyntheticRecord]
    validation_report: ValidationReport
    privacy_report: PrivacyReport
    success: bool = True
    metadata: Dict[str, Any] = Field(default_factory=dict)


class DataForgePipeline:
    """End-to-end orchestrator for synthetic dataset generation workflows.

    Coordinates:
    1. Generation via GenerationEngine.
    2. Quality and schema auditing via DataValidator.
    3. Duplication and leakage inspection via PrivacyEvaluator.
    4. Lineage and parameter audit logging via ProvenanceTracker.
    """

    def __init__(
        self,
        engine: Optional[GenerationEngine] = None,
        validator: Optional[DataValidator] = None,
        privacy_evaluator: Optional[PrivacyEvaluator] = None,
        tracker: Optional[ProvenanceTracker] = None,
        seed: Optional[int] = None,
    ) -> None:
        """Initialize the pipeline with engine, validator, evaluator, and tracker components.

        Args:
            engine: GenerationEngine instance. If None, a new one is initialized.
            validator: DataValidator instance. If None, a default validator is used.
            privacy_evaluator: PrivacyEvaluator instance. If None, a default evaluator is used.
            tracker: ProvenanceTracker instance. If None, a new tracker is initialized.
            seed: Optional integer seed for generation reproducibility.
        """
        self.engine = engine if engine is not None else GenerationEngine(seed=seed)
        self.validator = validator if validator is not None else DataValidator()
        self.privacy_evaluator = privacy_evaluator if privacy_evaluator is not None else PrivacyEvaluator()
        self.tracker = tracker if tracker is not None else ProvenanceTracker()

        if seed is not None and engine is None:
            self.engine.set_seed(seed)

    def run(
        self,
        data_type: Union[DataType, str],
        count: int = 1,
        reference_records: Optional[Sequence[SyntheticRecord]] = None,
        **kwargs: Any,
    ) -> PipelineResult:
        """Execute the full generation, validation, privacy, and provenance workflow.

        Args:
            data_type: Target data domain (e.g. DataType.PHISHING or 'phishing').
            count: Number of records to generate (must be >= 1).
            reference_records: Optional real holdout records to check for leakage.
            **kwargs: Generation arguments forwarded to the generator (e.g. label).

        Returns:
            A PipelineResult containing generated records and evaluation reports.

        Raises:
            ValueError: If count < 1 or data_type is unrecognized.
        """
        if count < 1:
            raise ValueError(f"Record count must be at least 1, got {count}.")

        # 1. Resolve DataType
        try:
            resolved_type = DataType(data_type)
        except ValueError:
            valid_types = [t.value for t in DataType]
            raise ValueError(
                f"Unsupported data type '{data_type}'. Supported types: {valid_types}"
            )

        # 2. Generate records using GenerationEngine
        generator = self.engine.get_generator(resolved_type)
        generator_name = type(generator).__name__
        records = self.engine.generate(data_type=resolved_type, count=count, **kwargs)

        # 3. Validate generated data
        validation_report = self.validator.validate_batch(records)

        # 4. Evaluate privacy and memorization risks
        privacy_report = self.privacy_evaluator.evaluate(
            synthetic_records=records,
            reference_records=reference_records,
        )

        # 5. Record lineage and provenance
        seed = getattr(generator, "seed", None)
        self.tracker.record_batch(
            records=records,
            generator_name=generator_name,
            seed=seed,
            configuration={"data_type": resolved_type.value, **kwargs},
        )

        # 6. Assess overall run success
        is_successful = validation_report.is_valid and (privacy_report.privacy_score > 0.0)

        return PipelineResult(
            data_type=resolved_type.value,
            requested_count=count,
            records=records,
            validation_report=validation_report,
            privacy_report=privacy_report,
            success=is_successful,
            metadata={
                "generator_name": generator_name,
                "seed": seed,
                "kwargs": kwargs,
            },
        )

    def run_from_config(
        self,
        config: DataForgeConfig,
        reference_records: Optional[Sequence[SyntheticRecord]] = None,
        **kwargs: Any,
    ) -> PipelineResult:
        """Execute the pipeline using a DataForgeConfig instance.

        Args:
            config: DataForgeConfig containing target generation settings.
            reference_records: Optional real holdout records to check for leakage.
            **kwargs: Extra parameters passed down to the generator.

        Returns:
            A PipelineResult instance.
        """
        if config.random_seed is not None:
            self.engine.set_seed(config.random_seed)

        return self.run(
            data_type=config.data_type,
            count=config.count,
            reference_records=reference_records,
            **kwargs,
        )
