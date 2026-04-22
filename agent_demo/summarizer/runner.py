"""Runner for Markdown Summarizer Agent."""

from __future__ import annotations

import os

from langchain.agents import create_agent
from langchain_openai import ChatOpenAI

from agent_demo.summarizer.config import load_summarizer_config
from agent_demo.summarizer.formatter import format_index_markdown, get_target_path
from agent_demo.summarizer.prompts import SYSTEM_PROMPT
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