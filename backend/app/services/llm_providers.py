"""Shared LLM provider defaults (OpenAI first for the OpenAI hackathon)."""

DEFAULT_LLM_BASE_URL = "https://api.openai.com/v1"
DEFAULT_LLM_MODEL = "gpt-4o-mini"
DEFAULT_VOICE = "JBFqnCBsd6RMkjVDRZzb"

# Presets shown in Settings. All remain OpenAI-compatible /v1 endpoints.
LLM_PROVIDERS = [
    {
        "id": "openai",
        "name": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "models": ["gpt-4o-mini", "gpt-4o", "gpt-4.1", "gpt-4.1-mini", "o4-mini"],
        "docs_url": "https://platform.openai.com/api-keys",
    },
    {
        "id": "ollama",
        "name": "Ollama Cloud",
        "base_url": "https://ollama.com/v1",
        "models": ["gpt-oss:120b", "qwen3.5:397b", "glm-5.2", "minimax-m3"],
        "docs_url": "https://docs.ollama.com/cloud",
    },
    {
        "id": "openrouter",
        "name": "OpenRouter",
        "base_url": "https://openrouter.ai/api/v1",
        "models": ["openai/gpt-4o-mini", "anthropic/claude-sonnet-4", "google/gemini-2.5-flash"],
        "docs_url": "https://openrouter.ai/keys",
    },
    {
        "id": "custom",
        "name": "Custom OpenAI-compatible",
        "base_url": "",
        "models": [],
        "docs_url": "",
    },
]


def provider_id_for_base_url(base_url: str) -> str:
    normalized = (base_url or "").strip().rstrip("/").lower()
    for provider in LLM_PROVIDERS:
        if provider["id"] == "custom":
            continue
        if provider["base_url"].rstrip("/").lower() == normalized:
            return str(provider["id"])
    return "custom"
