# LangChain Markdown Summarizer Agent Design

## Overview

A LangChain ReAct Agent that scans a directory of Markdown files, reads each file, summarizes the core logic via LLM, and outputs the results to a target directory with an index file.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      ReAct Agent                        │
│  ┌─────────────────────────────────────────────────┐    │
│  │              Tool: DirectoryScanner             │    │
│  │              Tool: FileReader                   │    │
│  │              Tool: MarkdownSummarizer           │    │
│  │              Tool: FileWriter                  │    │
│  └─────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────┐
│                    LangChain LLM                        │
│              (Ollama / OpenAI Compatible)              │
└─────────────────────────────────────────────────────────┘
```

## Components

### 1. Tools

| Tool | Description |
|------|-------------|
| `DirectoryScanner` | Scan a directory and return list of Markdown files |
| `FileReader` | Read content of a single Markdown file |
| `MarkdownSummarizer` | Call LLM to summarize core logic of file content |
| `FileWriter` | Write summary to target directory |

### 2. File Mapping

- `SOURCE_DIR/md_files/*.md` → `TARGET_DIR/md_files_summaries/*.md`
- `SOURCE_DIR/subdir/*.md` → `TARGET_DIR/subdir_summaries/*.md`
- `TARGET_DIR/index.md` → Master index with source-to-target mapping

### 3. Summary Format

Each summarized file contains:
- **File Title**: Original filename
- **One-line Summary**: 2-3 sentence overview
- **Key Points**: List of core logic, functions, classes, etc.

### 4. Configuration

```python
# config.py
SOURCE_DIR = "./source_markdowns"
TARGET_DIR = "./summarized"
LLM_MODEL = "ollama/llama3"  # or "openai/gpt-4"
LLM_BASE_URL = "http://localhost:11434"
```

### 5. Error Handling

- **File read failure**: Skip and log, continue with other files
- **LLM call failure**: Retry 2 times, write error marker if still fails
- **Directory not found**: Exit with error
- **Target file exists**: Overwrite

## Data Flow

```
SOURCE_DIR ──scan──▶ File List
                         │
                         ▼
                   Read File Content
                         │
                         ▼
                   LLM Summarize
                         │
                         ▼
                   Write to TARGET_DIR
                         │
                         ▼
                   Generate index.md
```

## Tech Stack

- **LangChain**: Agent framework
- **LangGraph** or **LangChain Agents**: ReAct implementation
- **Ollama** or **OpenAI Compatible API**: LLM backend
