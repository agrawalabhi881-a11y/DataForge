"""ML Utility Evaluation module for DataForge.

Implements the Train on Synthetic, Test on Real (TSTR) evaluation paradigm
to evaluate whether synthetic datasets can effectively train ML models for
real-world classification tasks.
"""

from typing import Any, List, Optional, Sequence, Union
import numpy as np
from pydantic import BaseModel, Field
from sklearn.base import BaseEstimator, clone
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score


class UtilityReport(BaseModel):
    """Structured report containing ML utility evaluation metrics.

    Attributes:
        accuracy: Fraction of correctly classified real samples.
        precision: Weighted precision on real test data.
        recall: Weighted recall on real test data.
        f1_score: Weighted harmonic mean of precision and recall.
        model_name: Name of the estimator used for evaluation.
        synthetic_sample_count: Number of synthetic training records used.
        real_sample_count: Number of real test records evaluated.
        classes: Unique class labels identified across datasets.
    """

    accuracy: float = Field(..., ge=0.0, le=1.0)
    precision: float = Field(..., ge=0.0, le=1.0)
    recall: float = Field(..., ge=0.0, le=1.0)
    f1_score: float = Field(..., ge=0.0, le=1.0)
    model_name: str
    synthetic_sample_count: int
    real_sample_count: int
    classes: List[Union[str, int]]


class UtilityEvaluator:
    """Evaluates the machine learning utility of synthetic data via TSTR.

    Trains a classifier entirely on synthetic data, then evaluates its prediction
    performance on unseen real data to determine if the synthetic distribution
    captures useful decision boundaries.
    """

    def __init__(
        self,
        model: Optional[BaseEstimator] = None,
        seed: Optional[int] = 42,
    ) -> None:
        """Initialize the UtilityEvaluator.

        Args:
            model: Scikit-learn estimator instance. Defaults to DecisionTreeClassifier.
            seed: Random seed for model reproducibility.
        """
        self.seed = seed
        if model is None:
            self.model = DecisionTreeClassifier(random_state=seed)
        else:
            self.model = model

    def _validate_inputs(
        self,
        X_syn: Any,
        y_syn: Any,
        X_real: Any,
        y_real: Any,
    ) -> None:
        """Validate input arrays and ensure non-empty datasets with matching lengths."""
        if X_syn is None or len(X_syn) == 0:
            raise ValueError("Synthetic feature set (X_synthetic) cannot be empty.")
        if y_syn is None or len(y_syn) == 0:
            raise ValueError("Synthetic label set (y_synthetic) cannot be empty.")
        if len(X_syn) != len(y_syn):
            raise ValueError(
                f"Synthetic features length ({len(X_syn)}) does not match labels length ({len(y_syn)})."
            )

        if X_real is None or len(X_real) == 0:
            raise ValueError("Real feature set (X_real) cannot be empty.")
        if y_real is None or len(y_real) == 0:
            raise ValueError("Real label set (y_real) cannot be empty.")
        if len(X_real) != len(y_real):
            raise ValueError(
                f"Real features length ({len(X_real)}) does not match labels length ({len(y_real)})."
            )

    def evaluate_tstr(
        self,
        X_synthetic: Sequence[Any],
        y_synthetic: Sequence[Any],
        X_real: Sequence[Any],
        y_real: Sequence[Any],
    ) -> UtilityReport:
        """Execute the Train on Synthetic, Test on Real (TSTR) evaluation.

        Args:
            X_synthetic: Feature matrix of synthetic data.
            y_synthetic: Labels of synthetic data.
            X_real: Feature matrix of real holdout data.
            y_real: Ground-truth labels of real holdout data.

        Returns:
            A UtilityReport summarizing classification performance on real data.

        Raises:
            ValueError: If any input array is empty or lengths mismatch.
        """
        self._validate_inputs(X_synthetic, y_synthetic, X_real, y_real)

        # Convert to numpy arrays
        X_train = np.asarray(X_synthetic)
        y_train = np.asarray(y_synthetic)
        X_test = np.asarray(X_real)
        y_test = np.asarray(y_real)

        # Clone model to ensure clean fit without state leakage
        estimator = clone(self.model)

        # Train model entirely on synthetic data
        estimator.fit(X_train, y_train)

        # Predict labels on real holdout test data
        y_pred = estimator.predict(X_test)

        # Calculate metrics
        acc = float(accuracy_score(y_test, y_pred))
        prec = float(precision_score(y_test, y_pred, average="weighted", zero_division=0))
        rec = float(recall_score(y_test, y_pred, average="weighted", zero_division=0))
        f1 = float(f1_score(y_test, y_pred, average="weighted", zero_division=0))

        # Identify unique classes
        classes = sorted(list(set(y_train).union(set(y_test))))

        return UtilityReport(
            accuracy=round(acc, 4),
            precision=round(prec, 4),
            recall=round(rec, 4),
            f1_score=round(f1, 4),
            model_name=type(estimator).__name__,
            synthetic_sample_count=len(y_train),
            real_sample_count=len(y_test),
            classes=[int(c) if isinstance(c, (int, np.integer)) else str(c) for c in classes],
        )
