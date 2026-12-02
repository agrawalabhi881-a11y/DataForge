from types import SimpleNamespace

from app.services.module_integrations import _merge_parsed_requirements


def _field(name, required=True, description=None):
    return SimpleNamespace(name=name, required=required, description=description)


def _request(features=None, labels=None):
    return SimpleNamespace(
        required_features=list(features or []),
        required_labels=list(labels or []),
        # These explicit controls must not be changed by LLM output.
        domain="phishing",
        record_count=25,
        output_format="csv",
    )


def test_llm_fields_and_labels_enrich_empty_request_lists():
    request = _request()
    parsed = SimpleNamespace(
        specification=None,
        partial_requirements=SimpleNamespace(
            fields=[
                _field("url"),
                _field("url_length"),
                _field("optional_note", required=False),
            ],
            labels=["benign", "phishing"],
            data_preference="synthetic_preferred",
            allow_synthetic_fallback=True,
        ),
        missing_fields=["domain", "target_records"],
    )

    result = _merge_parsed_requirements(request, parsed)

    assert request.required_features == ["url", "url_length"]
    assert request.required_labels == ["benign", "phishing"]
    assert result["status"] == "partial"
    assert result["inferred_features"] == ["url", "url_length"]
    assert result["inferred_labels"] == ["benign", "phishing"]
    assert result["missing_fields"] == ["domain", "target_records"]
    assert request.domain == "phishing"
    assert request.record_count == 25
    assert request.output_format == "csv"


def test_explicit_features_and_labels_are_preserved_and_deduplicated():
    request = _request(
        features=["url", "custom_feature"],
        labels=["phishing"],
    )
    parsed = SimpleNamespace(
        specification=SimpleNamespace(
            fields=[
                _field("url"),
                _field("url_length"),
                _field("custom_feature"),
            ],
            labels=["phishing", "benign"],
            data_preference="real_preferred",
            allow_synthetic_fallback=False,
        ),
        partial_requirements=None,
        missing_fields=[],
    )

    result = _merge_parsed_requirements(request, parsed)

    assert request.required_features == ["url", "custom_feature", "url_length"]
    assert request.required_labels == ["phishing", "benign"]
    assert result["status"] == "complete"


def test_optional_fields_are_not_promoted_to_required_features():
    request = _request()
    parsed = SimpleNamespace(
        specification=None,
        partial_requirements=SimpleNamespace(
            fields=[_field("optional_context", required=False)],
            labels=[],
            data_preference=None,
            allow_synthetic_fallback=None,
        ),
        missing_fields=["domain", "target_records"],
    )

    _merge_parsed_requirements(request, parsed)

    assert request.required_features == []
    assert request.required_labels == []
