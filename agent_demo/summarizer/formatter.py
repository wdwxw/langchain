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