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