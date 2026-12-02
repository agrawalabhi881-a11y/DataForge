import sys
from pathlib import Path

# The LLM package uses llm_schema as its top-level import package.
LLM_ROOT = Path(__file__).resolve().parents[1] / "llm"
sys.path.insert(0, str(LLM_ROOT))

from llm_schema.mapping.mapper import (  # noqa: E402
    ColumnProfile,
    DatasetProfile,
    deterministic_mapping,
)


def test_https_usage_maps_to_canonical_https_field():
    profile = DatasetProfile(
        path="request.csv",
        format="csv",
        columns=[
            ColumnProfile(name="HTTPS usage", data_type="bool"),
        ],
    )

    result = deterministic_mapping(profile, "phishing_urls")

    assert [(item.source, item.target) for item in result.mappings] == [
        ("HTTPS usage", "https")
    ]
    assert result.unmapped_columns == []
