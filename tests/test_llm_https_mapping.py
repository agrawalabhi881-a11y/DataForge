from app.services import module_integrations  # noqa: F401 - adds llm/ to the import path
from llm_schema.mapping.mapper import (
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
