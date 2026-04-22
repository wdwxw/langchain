"""LangChain tools for Markdown summarization."""

from __future__ import annotations

import glob
import os
from pathlib import Path

from langchain_core.tools import tool

from agent_demo.summarizer.config import load_summarizer_config
from agent_demo.summarizer.formatter import get_target_path

# Import SUMMARY_PROMPT at module level for use in summarize_markdown
from agent_demo.summarizer.prompts import SUMMARY_PROMPT  # noqa: E402


@tool
def scan_markdown_files(directory: str) -> str:
    """Scan a directory recursively for all Markdown files.

    Args:
        directory: Path to directory to scan

    Returns:
        List of absolute paths to .md files, one per line
    """
    config = load_summarizer_config()
    pattern = os.path.join(directory, "**/*.md")
    files = glob.glob(pattern, recursive=True)
    files.sort()
    return "\n".join(files) if files else "No markdown files found"


@tool
def read_markdown_file(file_path: str) -> str:
    """Read the content of a Markdown file.

    Args:
        file_path: Absolute path to the Markdown file

    Returns:
        Full content of the file
    """
    if not os.path.exists(file_path):
        return f"Error: File not found: {file_path}"

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as exc:
        return f"Error reading file: {exc}"


@tool
def write_summary(file_path: str, content: str) -> str:
    """Write a summary to the target directory.

    Args:
        file_path: Target file path (computed from source path)
        content: Summary content to write

    Returns:
        Success or error message
    """
    try:
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Successfully wrote summary to: {file_path}"
    except Exception as exc:
        return f"Error writing file: {exc}"


@tool
def get_target_file_path(source_file: str) -> str:
    """Compute the target file path for a source Markdown file.

    Args:
        source_file: Absolute path to source Markdown file

    Returns:
        Absolute path to target summary file
    """
    config = load_summarizer_config()
    target = get_target_path(config.source_dir, config.target_dir, source_file)
    return target


@tool
def summarize_markdown(content: str, filename: str) -> str:
    """Summarize Markdown content using LLM.

    Args:
        content: The full content of the Markdown file
        filename: The original filename for reference

    Returns:
        Summarized content in Markdown format with key points
    """
    from langchain_openai import ChatOpenAI

    config = load_summarizer_config()
    llm = ChatOpenAI(
        api_key=config.llm_api_key,
        model=config.llm_model,
        base_url=config.llm_base_url,
        temperature=config.llm_temperature,
    )

    prompt = SUMMARY_PROMPT.format(
        filename=filename,
        content=content[:8000]  # Truncate if too long
    )

    for attempt in range(config.max_retries):
        try:
            response = llm.invoke([{"role": "user", "content": prompt}])
            return response.content if hasattr(response, "content") else str(response)
        except Exception as exc:
            if attempt == config.max_retries - 1:
                return f"Error: Summarization failed after {config.max_retries} attempts: {exc}"
            continue


def get_summarizer_tools() -> list:
    """Return all summarizer tools."""
    return [
        scan_markdown_files,
        read_markdown_file,
        summarize_markdown,
        write_summary,
        get_target_file_path,
    ]