"""Tests for UtilityEvaluator and UtilityReport."""

import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier

from dataforge.evaluation.utility import UtilityEvaluator, UtilityReport


class TestUtilityEvaluator:
    """Test suite for TSTR evaluation workflow and metric validation."""

    def test_default_initialization(self) -> None:
        """UtilityEvaluator initializes with a default DecisionTreeClassifier."""
        evaluator = UtilityEvaluator()
        assert isinstance(evaluator.model, DecisionTreeClassifier)

    def test_evaluate_tstr_binary_classification(self) -> None:
        """TSTR evaluation produces structured metrics for binary classification."""
        evaluator = UtilityEvaluator(seed=42)

        # Synthetic training data
        X_syn = [[0.1, 0.2], [0.2, 0.1], [0.8, 0.9], [0.9, 0.8]]
        y_syn = [0, 0, 1, 1]

        # Real test holdout data
        X_real = [[0.15, 0.25], [0.85, 0.75]]
        y_real = [0, 1]

        report = evaluator.evaluate_tstr(X_syn, y_syn, X_real, y_real)

        assert isinstance(report, UtilityReport)
        assert report.model_name == "DecisionTreeClassifier"
        assert report.synthetic_sample_count == 4
        assert report.real_sample_count == 2
        assert report.classes == [0, 1]

        for metric in (report.accuracy, report.precision, report.recall, report.f1_score):
            assert 0.0 <= metric <= 1.0

        assert report.accuracy == 1.0

    def test_evaluate_tstr_multiclass_labels(self) -> None:
        """TSTR handles string-based multi-class labels gracefully."""
        evaluator = UtilityEvaluator(seed=42)

        X_syn = [
            [0.1, 0.1], [0.2, 0.1],  # benign
            [0.5, 0.5], [0.6, 0.5],  # suspicious
            [0.9, 0.9], [0.9, 0.8],  # malicious
        ]
        y_syn = ["benign", "benign", "suspicious", "suspicious", "malicious", "malicious"]

        X_real = [
            [0.15, 0.12],  # benign
            [0.55, 0.52],  # suspicious
            [0.88, 0.85],  # malicious
        ]
        y_real = ["benign", "suspicious", "malicious"]

        report = evaluator.evaluate_tstr(X_syn, y_syn, X_real, y_real)

        assert report.synthetic_sample_count == 6
        assert report.real_sample_count == 3
        assert set(report.classes) == {"benign", "suspicious", "malicious"}
        assert report.accuracy == 1.0

    def test_evaluate_tstr_with_custom_model(self) -> None:
        """Evaluator accepts custom scikit-learn models like LogisticRegression."""
        custom_model = LogisticRegression(random_state=42)
        evaluator = UtilityEvaluator(model=custom_model)

        X_syn = [[1.0], [2.0], [8.0], [9.0]]
        y_syn = [0, 0, 1, 1]
        X_real = [[1.5], [8.5]]
        y_real = [0, 1]

        report = evaluator.evaluate_tstr(X_syn, y_syn, X_real, y_real)
        assert report.model_name == "LogisticRegression"
        assert report.accuracy == 1.0

    def test_empty_synthetic_data_raises_value_error(self) -> None:
        """Empty synthetic datasets must raise ValueError."""
        evaluator = UtilityEvaluator()
        with pytest.raises(ValueError, match="Synthetic feature set .* cannot be empty"):
            evaluator.evaluate_tstr([], [], [[1.0]], [1])

        with pytest.raises(ValueError, match="Synthetic label set .* cannot be empty"):
            evaluator.evaluate_tstr([[1.0]], [], [[1.0]], [1])

    def test_empty_real_data_raises_value_error(self) -> None:
        """Empty real datasets must raise ValueError."""
        evaluator = UtilityEvaluator()
        with pytest.raises(ValueError, match="Real feature set .* cannot be empty"):
            evaluator.evaluate_tstr([[1.0]], [1], [], [])

        with pytest.raises(ValueError, match="Real label set .* cannot be empty"):
            evaluator.evaluate_tstr([[1.0]], [1], [[1.0]], [])

    def test_mismatched_feature_and_label_lengths_raises_value_error(self) -> None:
        """Length mismatches between features and labels must raise ValueError."""
        evaluator = UtilityEvaluator()

        # Mismatched synthetic lengths
        with pytest.raises(ValueError, match="Synthetic features length"):
            evaluator.evaluate_tstr([[1.0], [2.0]], [1], [[1.0]], [1])

        # Mismatched real lengths
        with pytest.raises(ValueError, match="Real features length"):
            evaluator.evaluate_tstr([[1.0]], [1], [[1.0], [2.0]], [1])
