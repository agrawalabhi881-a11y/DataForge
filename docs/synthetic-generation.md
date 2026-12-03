# Synthetic generation configuration

DataForge uses the shared multi-provider LLM client for synthetic generation when an LLM provider is configured.

## Generation mode

Set `DATAFORGE_SYNTHETIC_GENERATION_METHOD` on the backend:

- `auto` (default): use the configured LLM provider; use the domain rule-based generator only when no provider is configured.
- `llm`: require an LLM provider. Missing provider configuration is an explicit error.
- `rule_based`: explicitly use the existing domain generators.
- `hybrid`: generate a configurable share with the configured LLM provider and fill the remainder with the domain rule-based generator. Both generators must be available; missing LLM configuration is an explicit error.

For hybrid mode, `DATAFORGE_SYNTHETIC_HYBRID_LLM_RATIO` controls the LLM share (default `0.7`, valid range strictly between 0 and 1). For example, `0.7` means 70% LLM and 30% rule-based records. Hybrid mode requires at least two records so both generators contribute.

A configured provider that fails during generation is not silently replaced by rule-based output. The generation stage fails with the provider/validation error so the request does not conceal a failed LLM run.

## Provider configuration

Configure an API key and model for at least one provider. Supported pairs are:

- `GEMINI_API_KEY` and optional `GEMINI_MODEL` (defaults to `gemini-2.5-flash`).
- `GROQ_API_KEY` and `GROQ_MODEL`.
- `OPENROUTER_API_KEY` and `OPENROUTER_MODEL`.
- `XAI_API_KEY` and `XAI_MODEL`.
- `OPENAI_API_KEY` and `OPENAI_MODEL`.

Provider order is controlled by `LLM_PROVIDER_ORDER` (default: `gemini,groq,openrouter`). The existing client tries configured providers in order when a provider is rate-limited, unavailable, or returns an invalid structured batch.

## Validation and provenance

LLM output is requested in batches of at most 10 records and must satisfy the exact requested count, exact requested label, and required feature keys. Invalid batches are rejected. Each generated row is marked synthetic and carries its generation method/provider/model metadata.

Phishing URL examples are restricted to reserved example domains, `.test` hosts, and RFC 5737 documentation IP ranges. URL-derived fields such as `https_status`, `https_usage`, `ip_address_usage`, `ip_based_urls`, `domain`, `domain_length`, `url_length`, `dot_count`, and `number_of_dots` are recomputed from the URL rather than trusted from model output. Phishing URL duplicates are rejected for LLM-only runs; hybrid and rule-based runs attempt to replace duplicate URLs with unique rule-based records and fail explicitly if they cannot.

## Release verification

Run the deterministic contract and feature tests:

```bash
pytest -q tests/test_llm_synthetic_generation_contract.py tests/test_phishing_feature_extraction.py tests/test_synthetic_generation.py tests/test_llm_provider_defaults.py
```

Before declaring a production release, run a real dataset request with `DATAFORGE_SYNTHETIC_GENERATION_METHOD=llm` and configured provider credentials. Verify the generation job records `llm_based`, the final record count matches the request, every required feature is populated, provenance counts reconcile, final validation passes, and the export can be downloaded. Do not treat unit/contract tests as a substitute for this live provider-backed check.
