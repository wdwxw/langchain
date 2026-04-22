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
        source.parent.mkdir(parents=True, exist_ok=True)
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