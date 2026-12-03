from pathlib import Path
import sys

LLM_ROOT = Path(__file__).resolve().parents[1] / "llm"
if str(LLM_ROOT) not in sys.path:
    sys.path.insert(0, str(LLM_ROOT))

from llm_schema.config.loader import load_provider_settings
from llm_schema.config.provider import LLMProvider


def test_gemini_api_key_uses_default_flash_model_when_model_is_unset(monkeypatch, tmp_path):
    for name in (
        "GROQ_API_KEY", "GROQ_MODEL", "XAI_API_KEY", "XAI_MODEL",
        "OPENAI_API_KEY", "OPENAI_MODEL", "OPENROUTER_API_KEY", "OPENROUTER_MODEL",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "configured-test-credential")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    monkeypatch.setenv("LLM_PROVIDER_ORDER", "gemini")

    settings = load_provider_settings(env_file=tmp_path / "empty.env")

    assert settings.providers[LLMProvider.GEMINI].model == "gemini-2.5-flash"
    assert settings.available_providers == [LLMProvider.GEMINI]
