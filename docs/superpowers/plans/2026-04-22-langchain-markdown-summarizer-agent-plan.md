# Markdown Summarizer Agent Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a LangChain ReAct Agent that scans Markdown files from a source directory, summarizes each via LLM, and outputs to a target directory with an index.

**Architecture:** ReAct Agent with 4 tools (DirectoryScanner, FileReader, MarkdownSummarizer, FileWriter). Uses existing `agent_demo` patterns with `create_agent` from LangChain.

**Tech Stack:** LangChain, LangChain Core tools (@tool), Ollama/OpenAI compatible API, python-dotenv

---

## File Structure

```
agent_demo/
├── __init__.py              # Export summarizer functions
├── config.py                # Existing - add summarizer config
├── tools.py                 # Existing - add new tools here
├── app.py                   # Existing - may need modifications
└── summarizer/
    ├── __init__.py
    ├── config.py            # NEW: Summarizer-specific config
    ├── tools.py             # NEW: 4 new tools
    ├── prompts.py            # NEW: Summary prompt templates
    ├── formatter.py          # NEW: Markdown output formatting
    └── runner.py            # NEW: CLI entry point
tests/
└── agent_demo/
    └── summarizer/
        ├── __init__.py
        └── test_tools.py    # NEW: Tests for tools
```

---

## Task 1: Create summarizer config

**Files:**
- Create: `agent_demo/summarizer/__init__.py`
- Create: `agent_demo/summarizer/config.py`

- [ ] **Step 1: Create `agent_demo/summarizer/__init__.py`**

```python
"""Markdown Summarizer Agent."""
from agent_demo.summarizer.config import SummarizerConfig

__all__ = ["SummarizerConfig"]
```

- [ ] **Step 2: Create `agent_demo/summarizer/config.py`**

```python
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
```

- [ ] **Step 3: Commit**

```bash
git add agent_demo/summarizer/__init__.py agent_demo/summarizer/config.py
git commit -m "feat: add summarizer config module

Co-Authored-By: Claude (MiniMax-M2.7) <noreply@anthropic.com>"
```

---

## Task 2: Create prompt templates

**Files:**
- Create: `agent_demo/summarizer/prompts.py`

- [ ] **Step 1: Create `agent_demo/summarizer/prompts.py`**

```python
"""Prompt templates for Markdown summarization."""

SUMMARY_PROMPT = """You are a code analysis assistant. Analyze the following Markdown file and provide a summary.

## Your Task
1. Read the Markdown content carefully
2. Extract the core logic, key concepts, and important details
3. Provide a structured summary

## Output Format
Respond in Markdown with this structure:

## {filename}

### 一句话摘要
[2-3 sentences overview of the main purpose]

### 关键点
- [Key point 1]
- [Key point 2]
- [Key point 3]
... (as many as needed)

## Source File
`{filename}`

---

## Content to Analyze
{content}
"""

SYSTEM_PROMPT = """You are a ReAct-style assistant specialized in analyzing Markdown files.
Think step-by-step, use tools when needed, and provide concise summaries in Chinese.
Each file should be summarized with: a one-line summary and key points."""
```

- [ ] **Step 2: Commit**

```bash
git add agent_demo/summarizer/prompts.py
git commit -m "feat: add summarizer prompt templates

Co-Authored-By: Claude (MiniMax-M2.7) <noreply@anthropic.com>"
```

---

## Task 3: Create Markdown formatter

**Files:**
- Create: `agent_demo/summarizer/formatter.py`

- [ ] **Step 1: Create `agent_demo/summarizer/formatter.py`**

```python
"""Format summary output as Markdown."""

from __future__ import annotations

import os
from datetime import datetime


def format_index_markdown(mappings: list[dict]) -> str:
    """Generate index.md with source-to-target file mappings.

    Args:
        mappings: List of dicts with keys: source_path, target_path, status

    Returns:
        Formatted Markdown string
    """
    lines = [
        "# Markdown Summarization Index",
        "",
        f"Generated: {datetime.now().isoformat()}",
        "",
        "## File Mappings",
        "",
        "| Source File | Target File | Status |",
        "|-------------|-------------|--------|",
    ]

    for m in mappings:
        source = m["source_path"]
        target = m["target_path"]
        status = m.get("status", "unknown")
        lines.append(f"| `{source}` | `{target}` | {status} |")

    return "\n".join(lines)


def get_target_path(source_dir: str, target_dir: str, source_file: str) -> str:
    """Compute target path for a summarized file.

    Args:
        source_dir: Root source directory
        target_dir: Root target directory
        source_file: Full path to source file

    Returns:
        Target file path with _summaries suffix on parent directory.
        Example: SOURCE_DIR/subdir/note.md -> TARGET_DIR/subdir_summaries/note.md
    """
    rel_path = os.path.relpath(source_file, source_dir)
    parent_dir = os.path.dirname(rel_path)
    filename = os.path.basename(rel_path)

    if parent_dir:
        target_parent = parent_dir + "_summaries"
    else:
        target_parent = "_summaries"

    return os.path.join(target_dir, target_parent, filename)
```

- [ ] **Step 2: Commit**

```bash
git add agent_demo/summarizer/formatter.py
git commit -m "feat: add markdown formatter for index and summaries

Co-Authored-By: Claude (MiniMax-M2.7) <noreply@anthropic.com>"
```

---

## Task 4: Create tools

**Files:**
- Create: `agent_demo/summarizer/tools.py`

- [ ] **Step 1: Create `agent_demo/summarizer/tools.py`**

```python
"""LangChain tools for Markdown summarization."""

from __future__ import annotations

import glob
import os
from pathlib import Path

from langchain_core.tools import tool

from agent_demo.summarizer.config import load_summarizer_config
from agent_demo.summarizer.formatter import get_target_path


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
```

- [ ] **Step 2: Commit**

```bash
git add agent_demo/summarizer/tools.py
git commit -m "feat: add 5 LangChain tools for markdown summarizer

- scan_markdown_files: Find all .md files in directory
- read_markdown_file: Read file content
- summarize_markdown: LLM-based summarization with retry
- write_summary: Write summary to target
- get_target_file_path: Compute target path from source

Co-Authored-By: Claude (MiniMax-M2.7) <noreply@anthropic.com>"
```

---

## Task 5: Create runner CLI

**Files:**
- Create: `agent_demo/summarizer/runner.py`

- [ ] **Step 1: Create `agent_demo/summarizer/runner.py`**

```python
"""Runner for Markdown Summarizer Agent."""

from __future__ import annotations

import os

from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

from agent_demo.summarizer.config import load_summarizer_config
from agent_demo.summarizer.formatter import format_index_markdown, get_target_path
from agent_demo.summarizer.prompts import SUMMARY_PROMPT, SYSTEM_PROMPT
from agent_demo.summarizer.tools import get_summarizer_tools


def build_summarizer_agent():
    """Build the ReAct agent for Markdown summarization."""
    config = load_summarizer_config()

    model = ChatOpenAI(
        api_key=config.llm_api_key,
        model=config.llm_model,
        base_url=config.llm_base_url,
        temperature=config.llm_temperature,
    )

    tools = get_summarizer_tools()
    return create_agent(
        model=model,
        tools=tools,
        system_prompt=SYSTEM_PROMPT,
    )


def run_summarization(source_dir: str | None = None, target_dir: str | None = None):
    """Run the full summarization pipeline.

    Args:
        source_dir: Source directory override
        target_dir: Target directory override
    """
    config = load_summarizer_config()
    source_dir = source_dir or config.source_dir
    target_dir = target_dir or config.target_dir

    if not os.path.exists(source_dir):
        print(f"Error: Source directory not found: {source_dir}")
        return

    os.makedirs(target_dir, exist_ok=True)

    agent = build_summarizer_agent()
    mappings = []

    # Scan for files
    print(f"Scanning: {source_dir}")
    scan_result = agent.invoke({
        "messages": [{
            "role": "user",
            "content": f'Scan this directory for markdown files: {source_dir}\n\nUse scan_markdown_files tool.'
        }]
    })
    print(scan_result)

    # Get file list from scan result
    files = []
    for msg in scan_result.get("messages", []):
        content = getattr(msg, "content", "")
        if content and "No markdown files" not in content:
            files = [f.strip() for f in content.strip().split("\n") if f.strip() and not f.startswith("Error")]

    if not files:
        print("No markdown files found.")
        return

    print(f"Found {len(files)} files")

    # Process each file
    for i, file_path in enumerate(files, 1):
        print(f"[{i}/{len(files)}] Processing: {file_path}")

        # Read file
        read_result = agent.invoke({
            "messages": [{
                "role": "user",
                "content": f'Read the content of this file:\n{file_path}\n\nUse read_markdown_file tool.'
            }]
        })

        content = ""
        for msg in read_result.get("messages", []):
            c = getattr(msg, "content", "")
            if c and not c.startswith("Error") and len(c) > 50:
                content = c
                break

        if not content:
            mappings.append({
                "source_path": file_path,
                "target_path": "",
                "status": "read_error"
            })
            continue

        filename = os.path.basename(file_path)

        # Generate summary using the agent's summarize_markdown tool
        summarize_result = agent.invoke({
            "messages": [{
                "role": "user",
                "content": f'Summarize this Markdown content:\n\nFilename: {filename}\n\nContent:\n{content[:8000]}\n\nUse summarize_markdown tool.'
            }]
        })

        summary = ""
        for msg in summarize_result.get("messages", []):
            c = getattr(msg, "content", "")
            if c and not c.startswith("Error") and len(c) > 50:
                summary = c
                break

        if not summary or summary.startswith("Error"):
            mappings.append({
                "source_path": file_path,
                "target_path": "",
                "status": summary if summary else "summarize_error"
            })
            print(f"  -> Error: {summary or 'summarize_error'}")
            continue

        # Write summary
        target_path = get_target_path(source_dir, target_dir, file_path)
        write_result = agent.invoke({
            "messages": [{
                "role": "user",
                "content": f'Write this summary to: {target_path}\n\nContent:\n{summary}\n\nUse write_summary tool.'
            }]
        })

        mappings.append({
            "source_path": file_path,
            "target_path": target_path,
            "status": "success"
        })
        print(f"  -> {target_path}")

    # Generate index
    index_path = os.path.join(target_dir, "index.md")
    index_content = format_index_markdown(mappings)
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(index_content)

    print(f"\nDone! Index: {index_path}")
    return mappings


if __name__ == "__main__":
    import sys
    source = sys.argv[1] if len(sys.argv) > 1 else None
    target = sys.argv[2] if len(sys.argv) > 2 else None
    run_summarization(source, target)
```

- [ ] **Step 2: Commit**

```bash
git add agent_demo/summarizer/runner.py
git commit -m "feat: add summarizer runner with CLI

- build_summarizer_agent: Create ReAct agent
- run_summarization: Full pipeline with index generation

Co-Authored-By: Claude (MiniMax-M2.7) <noreply@anthropic.com>"
```

---

## Task 6: Write tests for tools

**Files:**
- Create: `tests/agent_demo/summarizer/__init__.py`
- Create: `tests/agent_demo/summarizer/test_tools.py`

- [ ] **Step 1: Create test structure**

```bash
mkdir -p tests/agent_demo/summarizer
touch tests/agent_demo/summarizer/__init__.py
```

- [ ] **Step 2: Create `tests/agent_demo/summarizer/test_tools.py`**

```python
"""Tests for summarizer tools."""

import os
import tempfile
from unittest.mock import patch

import pytest

from agent_demo.summarizer.tools import (
    get_target_file_path,
    get_summarizer_tools,
    read_markdown_file,
    scan_markdown_files,
    write_summary,
)


class TestScanMarkdownFiles:
    def test_finds_markdown_files(self, tmp_path):
        (tmp_path / "a.md").write_text("# A")
        (tmp_path / "b.md").write_text("# B")
        (tmp_path / "c.txt").write_text("# C")

        result = scan_markdown_files.invoke({"directory": str(tmp_path)})

        assert "a.md" in result
        assert "b.md" in result
        assert "c.txt" not in result

    def test_empty_directory(self, tmp_path):
        result = scan_markdown_files.invoke({"directory": str(tmp_path)})
        assert "No markdown files found" in result


class TestReadMarkdownFile:
    def test_reads_file_content(self, tmp_path):
        file = tmp_path / "test.md"
        file.write_text("# Hello\n\nContent here.")

        result = read_markdown_file.invoke({"file_path": str(file)})
        assert "Hello" in result
        assert "Content here" in result

    def test_file_not_found(self):
        result = read_markdown_file.invoke({"file_path": "/nonexistent/file.md"})
        assert "Error" in result


class TestWriteSummary:
    def test_writes_file(self, tmp_path):
        target = tmp_path / "subdir" / "summary.md"
        content = "# Summary\n\nTest content."

        result = write_summary.invoke({
            "file_path": str(target),
            "content": content
        })

        assert "Successfully" in result
        assert target.exists()
        assert target.read_text() == content


class TestGetTargetFilePath:
    @patch("agent_demo.summarizer.tools.load_summarizer_config")
    def test_computes_target_path_with_subdir(self, mock_config, tmp_path):
        """Test that subdirectory gets _summaries suffix, not file."""
        mock_config.return_value.source_dir = str(tmp_path / "source")
        mock_config.return_value.target_dir = str(tmp_path / "target")

        source = tmp_path / "source" / "docs" / "note.md"
        source.parent.mkdir(parents=True)
        source.write_text("# Note")

        result = get_target_file_path.invoke({"source_file": str(source)})

        # Should be: target/docs_summaries/note.md (directory suffix)
        assert "target" in result
        assert "docs_summaries" in result  # directory gets suffix, not file
        assert result.endswith("note.md")

    @patch("agent_demo.summarizer.tools.load_summarizer_config")
    def test_computes_target_path_root_file(self, mock_config, tmp_path):
        """Test root-level file gets _summaries directory."""
        mock_config.return_value.source_dir = str(tmp_path / "source")
        mock_config.return_value.target_dir = str(tmp_path / "target")

        source = tmp_path / "source" / "readme.md"
        source.write_text("# Readme")

        result = get_target_file_path.invoke({"source_file": str(source)})

        # Should be: target/_summaries/readme.md
        assert "target" in result
        assert "_summaries" in result
        assert result.endswith("readme.md")


class TestGetTools:
    def test_returns_all_tools(self):
        tools = get_summarizer_tools()
        tool_names = [t.name for t in tools]

        assert "scan_markdown_files" in tool_names
        assert "read_markdown_file" in tool_names
        assert "summarize_markdown" in tool_names
        assert "write_summary" in tool_names
        assert "get_target_file_path" in tool_names
```

- [ ] **Step 3: Run tests**

```bash
cd /usr/local/work/data1/ai/langchain && python -m pytest tests/agent_demo/summarizer/test_tools.py -v
```

Expected: Tests pass

- [ ] **Step 4: Commit**

```bash
git add tests/agent_demo/summarizer/__init__.py tests/agent_demo/summarizer/test_tools.py
git commit -m "test: add tests for summarizer tools

Co-Authored-By: Claude (MiniMax-M2.7) <noreply@anthropic.com>"
```

---

## Task 7: Update module exports

**Files:**
- Modify: `agent_demo/__init__.py`

- [ ] **Step 1: Update `agent_demo/__init__.py`**

```python
"""Agent Demo - LangChain ReAct Agent examples."""

from agent_demo.summarizer import SummarizerConfig
from agent_demo.summarizer.runner import run_summarization

__all__ = ["SummarizerConfig", "run_summarization"]
```

- [ ] **Step 2: Commit**

```bash
git add agent_demo/__init__.py
git commit -m "feat: export summarizer from agent_demo package

Co-Authored-By: Claude (MiniMax-M2.7) <noreply@anthropic.com>"
```

---

## Summary

After all tasks complete, you can run:

```bash
# Set environment variables
export SUMMARIZER_SOURCE_DIR="./source_markdowns"
export SUMMARIZER_TARGET_DIR="./summarized"
export SUMMARIZER_LLM_MODEL="Qwen3.5-4B-MLX-4bit"
export SUMMARIZER_LLM_BASE_URL="http://127.0.0.1:8000/v1"

# Run the summarizer
python -m agent_demo.summarizer.runner
# Or with arguments:
python -m agent_demo.summarizer.runner /path/to/source /path/to/target
```
