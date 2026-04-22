from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class SummarizerConfig:
    source_dir: str
    target_dir: str
    llm_model: str
    llm_base_url: str
    llm_temperature: float
    llm_api_key: str
    max_retries: int


def load_summarizer_config() -> SummarizerConfig:
    from dotenv import load_dotenv
    load_dotenv()

    return SummarizerConfig(
        source_dir=os.getenv("SUMMARIZER_SOURCE_DIR", "./source_markdowns"),
        target_dir=os.getenv("SUMMARIZER_TARGET_DIR", "./summarized"),
        llm_model=os.getenv("SUMMARIZER_LLM_MODEL", "Qwen3.5-4B-MLX-4bit"),
        llm_base_url=os.getenv("SUMMARIZER_LLM_BASE_URL", "http://127.0.0.1:8000/v1"),
        llm_temperature=float(os.getenv("SUMMARIZER_LLM_TEMPERATURE", "0")),
        llm_api_key=os.getenv("SUMMARIZER_API_KEY", "sk-local"),
        max_retries=int(os.getenv("SUMMARIZER_MAX_RETRIES", "2")),
    )