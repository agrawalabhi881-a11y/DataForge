import pytest
from pydantic import ValidationError

from app.schemas.request import RequestCreate


def make_request(**overrides):
    values = {
        "project_id": 1,
        "requirements": "Create a phishing URL dataset with malicious and benign labels.",
        "domain": "phishing",
        "record_count": 100,
        "output_format": "csv",
    }
    values.update(overrides)
    return RequestCreate(**values)


@pytest.mark.parametrize(
    "strategy",
    ["real_only", "synthetic_only", "real_plus_synthetic"],
)
def test_request_accepts_explicit_generation_strategies(strategy):
    request = make_request(strategy=strategy)
    assert request.strategy == strategy


def test_request_defaults_to_adaptive_when_strategy_is_omitted():
    request = make_request()
    assert request.strategy is None


def test_request_rejects_unknown_generation_strategy():
    with pytest.raises(ValidationError):
        make_request(strategy="adaptive")
