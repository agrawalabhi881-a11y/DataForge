"""Tests for DataForgePipeline and PipelineResult."""

from typing import Any
import pytest

from dataforge.common.schemas import DataType, GenerationMethod, SyntheticRecord
from dataforge.engines.generation_engine import GenerationEngine
from dataforge.evaluation.privacy import PrivacyEvaluator
from dataforge.evaluation.validator import DataValidator
from dataforge.pipelines.pipeline import DataForgePipeline, PipelineResult
from dataforge.provenance.tracker import ProvenanceTracker


class TestDataForgePipeline:
    """Test suite for DataForgePipeline orchestration, validation, and provenance."""

    def test_pipeline_default_initialization(self) -> None:
        """Pipeline initializes with default engine, validator, privacy evaluator, and tracker."""
        pipeline = DataForgePipeline()
        assert isinstance(pipeline.engine, GenerationEngine)
        assert isinstance(pipeline.validator, DataValidator)
        assert isinstance(pipeline.privacy_evaluator, PrivacyEvaluator)
        assert isinstance(pipeline.tracker, ProvenanceTracker)

    def test_pipeline_custom_components_injection(self) -> None:
        """Pipeline accepts custom injected components."""
        custom_engine = GenerationEngine(seed=999)
        custom_validator = DataValidator()
        custom_privacy = PrivacyEvaluator()
        custom_tracker = ProvenanceTracker()

        pipeline = DataForgePipeline(
            engine=custom_engine,
            validator=custom_validator,
            privacy_evaluator=custom_privacy,
            tracker=custom_tracker,
        )

        assert pipeline.engine is custom_engine
        assert pipeline.validator is custom_validator
        assert pipeline.privacy_evaluator is custom_privacy
        assert pipeline.tracker is custom_tracker

    def test_run_phishing_generation_end_to_end(self) -> None:
        """Pipeline successfully generates, validates, audits, and tracks phishing records."""
        pipeline = DataForgePipeline(seed=42)
        result = pipeline.run(data_type=DataType.PHISHING, count=5, label="benign")

        assert isinstance(result, PipelineResult)
        assert result.data_type == "phishing"
        assert result.requested_count == 5
        assert len(result.records) == 5
        assert all(r.label == "benign" for r in result.records)

        # Validation checks
        assert result.validation_report.is_valid is True
        assert result.validation_report.valid_records == 5

        # Privacy checks
        assert result.privacy_report.privacy_score == 1.0
        assert result.privacy_report.duplicate_records == 0

        # Run outcome
        assert result.success is True

        # Provenance verification
        assert len(pipeline.tracker) == 5
        for rec in result.records:
            assert pipeline.tracker.has(rec.record_id) is True
            entry = pipeline.tracker.get(rec.record_id)
            assert entry.generator_name == "PhishingGenerator"
            assert entry.random_seed == 42

    @pytest.mark.parametrize(
        "data_type_arg",
        [
            DataType.ATTACK_LOGS,
            "attack_logs",
            DataType.CODE,
            "code",
            DataType.USER_BEHAVIOR,
            "user_behavior",
        ],
    )
    def test_run_across_all_data_types(self, data_type_arg: Any) -> None:
        """Pipeline runs successfully for all supported DataTypes via Enum or string."""
        pipeline = DataForgePipeline(seed=10)
        result = pipeline.run(data_type=data_type_arg, count=3)

        assert result.success is True
        assert len(result.records) == 3
        assert result.validation_report.is_valid is True
        assert result.privacy_report.privacy_score > 0.0

    @pytest.mark.parametrize("invalid_count", [0, -1, -5])
    def test_run_invalid_count_raises_value_error(self, invalid_count: int) -> None:
        """Pipeline rejects invalid generation counts."""
        pipeline = DataForgePipeline()
        with pytest.raises(ValueError, match="Record count must be at least 1"):
            pipeline.run(DataType.CODE, count=invalid_count)

    def test_run_invalid_data_type_raises_value_error(self) -> None:
        """Pipeline rejects unsupported data types."""
        pipeline = DataForgePipeline()
        with pytest.raises(ValueError, match="Unsupported data type 'network_flows'"):
            pipeline.run("network_flows", count=3)

    def test_run_with_reference_records_detects_leakage(self) -> None:
        """Pipeline detects matching reference records when holdout data is provided."""
        pipeline = DataForgePipeline(seed=777)

        # Pre-generate a known reference record
        ref_record = pipeline.engine.generate_single(DataType.PHISHING, label="benign")

        # Re-seed pipeline so it reproduces the exact same record
        pipeline.engine.set_seed(777)
        result = pipeline.run(
            data_type=DataType.PHISHING,
            count=1,
            reference_records=[ref_record],
            label="benign",
        )

        assert result.privacy_report.matching_reference_records == 1
        assert any("matching reference data" in w for w in result.privacy_report.privacy_warnings)

    def test_seed_reproducibility(self) -> None:
        """Two pipeline executions with identical seeds produce identical datasets."""
        pipe1 = DataForgePipeline(seed=555)
        pipe2 = DataForgePipeline(seed=555)

        res1 = pipe1.run(DataType.PHISHING, count=4)
        res2 = pipe2.run(DataType.PHISHING, count=4)

        urls1 = [r.metadata["url"] for r in res1.records]
        urls2 = [r.metadata["url"] for r in res2.records]
        assert urls1 == urls2
