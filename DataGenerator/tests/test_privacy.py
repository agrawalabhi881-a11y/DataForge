"""Tests for PrivacyEvaluator and PrivacyReport."""

import pytest

from dataforge.common.schemas import DataType, GenerationMethod, SyntheticRecord
from dataforge.evaluation.privacy import PrivacyEvaluator, PrivacyReport
from dataforge.generators.phishing import PhishingGenerator


class TestPrivacyEvaluator:
    """Test suite for PrivacyEvaluator checks, leakage detection, and scoring."""

    def test_evaluate_clean_dataset(self) -> None:
        """A unique synthetic dataset with no reference matches achieves a perfect score."""
        generator = PhishingGenerator(seed=42)
        records = generator.generate_batch(count=5)

        evaluator = PrivacyEvaluator()
        report = evaluator.evaluate(records)

        assert isinstance(report, PrivacyReport)
        assert report.total_records == 5
        assert report.duplicate_records == 0
        assert report.duplicate_ids == 0
        assert report.matching_reference_records == 0
        assert report.privacy_warnings == []
        assert report.privacy_score == 1.0

    def test_detects_internal_duplicate_records(self) -> None:
        """Evaluator detects semantic duplicate records and applies a privacy penalty."""
        evaluator = PrivacyEvaluator()

        record1 = SyntheticRecord(
            record_id="rec-01",
            data_type=DataType.PHISHING,
            label="benign",
            generation_method=GenerationMethod.RULE_BASED,
            metadata={"url": "https://example.com/home"},
        )
        record2 = SyntheticRecord(
            record_id="rec-02",  # Different ID, identical payload
            data_type=DataType.PHISHING,
            label="benign",
            generation_method=GenerationMethod.RULE_BASED,
            metadata={"url": "https://example.com/home"},
        )

        report = evaluator.evaluate([record1, record2])

        assert report.total_records == 2
        assert report.duplicate_records == 1
        assert report.privacy_score < 1.0
        assert any("duplicate payload record" in w for w in report.privacy_warnings)

    def test_detects_duplicate_record_ids(self) -> None:
        """Evaluator detects primary identifier collisions in synthetic data."""
        evaluator = PrivacyEvaluator()

        record1 = SyntheticRecord(
            record_id="colliding-id-01",
            data_type=DataType.CODE,
            label="secure",
            generation_method=GenerationMethod.RULE_BASED,
            metadata={"sample": "code_a"},
        )
        record2 = SyntheticRecord(
            record_id="colliding-id-01",  # Same ID
            data_type=DataType.CODE,
            label="vulnerable",
            generation_method=GenerationMethod.RULE_BASED,
            metadata={"sample": "code_b"},
        )

        report = evaluator.evaluate([record1, record2])

        assert report.duplicate_ids == 1
        assert any("duplicate record ID" in w for w in report.privacy_warnings)

    def test_detects_matching_reference_records(self) -> None:
        """Evaluator detects memorization/leakage when synthetic data mirrors real reference records."""
        evaluator = PrivacyEvaluator()

        ref_record = SyntheticRecord(
            record_id="ref-01",
            data_type=DataType.ATTACK_LOGS,
            label="malicious",
            generation_method=GenerationMethod.RULE_BASED,
            metadata={"event_type": "SQL_INJECTION", "source_ip": "192.0.2.1"},
        )

        syn_matching = SyntheticRecord(
            record_id="syn-01",
            data_type=DataType.ATTACK_LOGS,
            label="malicious",
            generation_method=GenerationMethod.RULE_BASED,
            metadata={"event_type": "SQL_INJECTION", "source_ip": "192.0.2.1"},
        )

        syn_distinct = SyntheticRecord(
            record_id="syn-02",
            data_type=DataType.ATTACK_LOGS,
            label="normal",
            generation_method=GenerationMethod.RULE_BASED,
            metadata={"event_type": "USER_LOGIN_SUCCESS", "source_ip": "192.0.2.2"},
        )

        report = evaluator.evaluate(
            synthetic_records=[syn_matching, syn_distinct],
            reference_records=[ref_record],
        )

        assert report.total_records == 2
        assert report.matching_reference_records == 1
        assert report.privacy_score < 1.0
        assert any("matching reference data" in w for w in report.privacy_warnings)

    def test_empty_synthetic_dataset_raises_value_error(self) -> None:
        """Empty synthetic dataset must raise ValueError."""
        evaluator = PrivacyEvaluator()
        with pytest.raises(ValueError, match="Synthetic dataset cannot be empty"):
            evaluator.evaluate([])

    def test_empty_reference_dataset_handled_cleanly(self) -> None:
        """Empty reference dataset evaluates cleanly with zero reference matches."""
        evaluator = PrivacyEvaluator()
        generator = PhishingGenerator(seed=1)
        records = generator.generate_batch(count=3)

        report = evaluator.evaluate(records, reference_records=[])
        assert report.total_records == 3
        assert report.matching_reference_records == 0
        assert report.privacy_score == 1.0

    def test_non_synthetic_record_inputs_raise_value_error(self) -> None:
        """Non-SyntheticRecord instances in synthetic or reference sets raise ValueError."""
        evaluator = PrivacyEvaluator()
        rec = PhishingGenerator().generate()

        with pytest.raises(ValueError, match="Expected SyntheticRecord at index 0"):
            evaluator.evaluate(["invalid_record"])

        with pytest.raises(ValueError, match="Expected SyntheticRecord in reference data"):
            evaluator.evaluate([rec], reference_records=["invalid_ref"])

    def test_privacy_score_bounded_between_zero_and_one(self) -> None:
        """Privacy score stays bounded within [0.0, 1.0] even under extreme leakage/duplicates."""
        evaluator = PrivacyEvaluator()

        identical_rec = SyntheticRecord(
            record_id="dup-all",
            data_type=DataType.USER_BEHAVIOR,
            label="normal",
            generation_method=GenerationMethod.RULE_BASED,
            metadata={"user": "same"},
        )

        # 5 identical records matching reference
        batch = [identical_rec for _ in range(5)]
        report = evaluator.evaluate(batch, reference_records=[identical_rec])

        assert 0.0 <= report.privacy_score <= 1.0
        assert report.privacy_score < 0.2  # Heavy penalties applied
