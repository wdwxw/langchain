from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class ModelConfig:
    api_key: str
    model: str
    base_url: str
    temperature: float
    reasoning_split: bool
    provider: str


def _get_bool_env(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def load_config() -> ModelConfig:
    load_dotenv()

    # Many local OpenAI-compatible servers don't enforce API keys.
    api_key = os.getenv("OPENAI_API_KEY", "sk-local").strip() or "sk-local"

    return ModelConfig(
        api_key=api_key,
        model=os.getenv("OPENAI_MODEL", "Qwen3.5-4B-MLX-4bit").strip(),
        base_url=os.getenv("OPENAI_BASE_URL", "http://127.0.0.1:8000/v1").strip(),
        temperature=float(os.getenv("OPENAI_TEMPERATURE", "0")),
        reasoning_split=_get_bool_env("OPENAI_REASONING_SPLIT", True),
        provider=os.getenv("LLM_PROVIDER", "auto").strip().lower(),
    )
