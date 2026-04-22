# Markdown Summarizer Agent - 技术交接文档

## 1. 项目目录结构

```
/usr/local/work/data1/ai/langchain/
├── agent_demo/                    # 主包
│   ├── __init__.py                # 包导出：SummarizerConfig, run_summarization
│   ├── app.py                    # 原始 Agent demo（参考用）
│   ├── config.py                 # 原始配置类（参考用）
│   ├── tools.py                  # 原始工具：calculator, current_time
│   ├── middleware.py             # 原始中间件
│   ├── research_tool.py          # 原始研究工具
│   └── summarizer/               # ★ Summarizer 模块
│       ├── __init__.py
│       ├── config.py             # SummarizerConfig 配置类
│       ├── tools.py              # 5 个 @tool 函数
│       ├── prompts.py            # SUMMARY_PROMPT, SYSTEM_PROMPT
│       ├── formatter.py          # format_index_markdown, get_target_path
│       └── runner.py             # build_summarizer_agent, run_summarization
│
├── tests/
│   ├── functional_test.py       # 原始功能测试
│   └── agent_demo/summarizer/
│       ├── __init__.py
│       └── test_tools.py         # Summarizer 工具单元测试（8 个用例）
│
├── docs/superpowers/            # 设计文档
│   ├── specs/                   # 设计规格
│   └── plans/                    # 实施计划
│
├── pyproject.toml               # 项目依赖
├── uv.lock                      # 锁定的依赖版本
├── .env                         # 环境变量（需用户创建）
└── README.md                     # 使用说明
```

---

## 2. 模块调用关系链路

```
runner.py (入口)
  │
  ├── load_summarizer_config()         → config.py
  │                                      └→ SummarizerConfig ( dataclass )
  │
  ├── build_summarizer_agent()         → create_agent()       → langchain.agents
  │   │                                    │
  │   │                                    └── ChatOpenAI     → langchain_openai
  │   │
  │   └── get_summarizer_tools()         → tools.py
  │                                         │
  │                                         ├── scan_markdown_files  (@tool)
  │                                         ├── read_markdown_file   (@tool)
  │                                         ├── summarize_markdown   (@tool)
  │                                         ├── write_summary        (@tool)
  │                                         └── get_target_file_path (@tool)
  │
  ├── get_target_path()                 → formatter.py
  │
  └── format_index_markdown()           → formatter.py
```

### 完整调用链（run_summarization）

```
run_summarization(source_dir, target_dir)
  │
  ├─> build_summarizer_agent()
  │     │
  │     └─> create_agent(model, tools, system_prompt)
  │
  ├─> agent.invoke() → scan_markdown_files tool
  │     │
  │     └─> glob.glob("**/*.md") → file list
  │
  ├─> for each file:
  │     │
  │     ├─> agent.invoke() → read_markdown_file tool
  │     │     │
  │     │     └─> open(file, 'r').read()
  │     │
  │     ├─> agent.invoke() → summarize_markdown tool
  │     │     │
  │     │     └─> ChatOpenAI.invoke() → LLM API
  │     │
  │     ├─> get_target_path() → formatter.py
  │     │
  │     └─> agent.invoke() → write_summary tool
  │           │
  │           └─> open(file, 'w').write()
  │
  └─> format_index_markdown(mappings) → index.md
```

---

## 3. 流程图

### 3.1 整体流程

```
┌─────────────────────────────────────────────────────────────────┐
│                        用户调用                                  │
│            run_summarization(source_dir, target_dir)           │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  1. 配置加载                                                    │
│     load_summarizer_config() → SummarizerConfig                  │
│     source_dir / target_dir / llm_model / llm_base_url / ...     │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  2. 构建 Agent                                                  │
│     build_summarizer_agent()                                   │
│     ChatOpenAI(model, api_key, base_url, temperature)           │
│     + 5 tools (scan/read/summarize/write/get_target_path)       │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  3. 扫描文件                                                    │
│     agent.invoke(scan_markdown_files)                           │
│     → 返回文件列表: ["path/a.md", "path/b.md", ...]             │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  4. 遍历每个文件                                                │
│                                                                 │
│     ┌───────────────────────────────────────────────────────┐    │
│     │  4.1 读取文件                                          │    │
│     │      agent.invoke(read_markdown_file)                 │    │
│     │      → 返回文件内容                                    │    │
│     └───────────────────────────────────────────────────────┘    │
│                              │                                  │
│                              ▼                                  │
│     ┌───────────────────────────────────────────────────────┐    │
│     │  4.2 生成总结                                          │    │
│     │      agent.invoke(summarize_markdown)                │    │
│     │      → LLM 调用 → 返回总结内容                          │    │
│     └───────────────────────────────────────────────────────┘    │
│                              │                                  │
│                              ▼                                  │
│     ┌───────────────────────────────────────────────────────┐    │
│     │  4.3 写入目标文件                                       │    │
│     │      get_target_path() → 计算目标路径                  │    │
│     │      agent.invoke(write_summary)                      │    │
│     │      → 写入 TARGET/docs_summaries/file.md             │    │
│     └───────────────────────────────────────────────────────┘    │
│                              │                                  │
│                              ▼                                  │
│     ┌───────────────────────────────────────────────────────┐    │
│     │  4.4 记录映射                                          │    │
│     │      mappings.append({source, target, status})         │    │
│     └───────────────────────────────────────────────────────┘    │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│  5. 生成索引                                                    │
│     format_index_markdown(mappings) → index.md                  │
│     包含 source→target 映射表 + 状态                             │
└─────────────────────────────────────────────────────────────────┘
```

### 3.2 单文件处理流程

```
    file_path
        │
        ▼
┌───────────────┐
│ read_markdown│ ──open()──> content (string)
└───────────────┘
        │
        ▼
┌───────────────┐
│summarize_md  │ ──ChatOpenAI()──> LLM API ──> summary (string)
└───────────────┘
        │
        ▼
┌───────────────┐
│get_target_path│ ──path computation──> target_path
└───────────────┘
        │
        ▼
┌───────────────┐
│ write_summary│ ──open('w')──> file written
└───────────────┘
        │
        ▼
   mappings.append({...})
```

---

## 4. 数据结构

### 4.1 SummarizerConfig

```python
@dataclass(frozen=True)
class SummarizerConfig:
    source_dir: str          # 源目录路径
    target_dir: str         # 目标目录路径
    llm_model: str          # 模型名称
    llm_base_url: str       # API 地址
    llm_temperature: float  # 温度参数
    llm_api_key: str        # API Key
    max_retries: int        # 最大重试次数
```

### 4.2 mappings（文件映射列表）

```python
# 类型: list[dict]
mappings = [
    {
        "source_path": "/abs/path/to/source/docs/note.md",
        "target_path": "/abs/path/to/target/docs_summaries/note.md",
        "status": "success"           # 或 "read_error" / "summarize_error"
    },
    {
        "source_path": "/abs/path/to/source/readme.md",
        "target_path": "/abs/path/to/target/_summaries/readme.md",
        "status": "success"
    },
    ...
]
```

### 4.3 文件路径映射规则

| 源文件类型 | 源路径示例 | 目标路径示例 |
|-----------|-----------|-------------|
| 子目录文件 | `SOURCE/docs/note.md` | `TARGET/docs_summaries/note.md` |
| 根目录文件 | `SOURCE/readme.md` | `TARGET/_summaries/readme.md` |

**规则：**
- 父目录名 + `_summaries` 作为目标子目录
- 根目录文件映射到 `_summaries` 子目录

### 4.4 工具函数签名

```python
@tool
def scan_markdown_files(directory: str) -> str:
    """返回所有 .md 文件路径，每行一个"""

@tool
def read_markdown_file(file_path: str) -> str:
    """返回文件全部内容，或 Error:xxx"""

@tool
def write_summary(file_path: str, content: str) -> str:
    """返回 'Successfully wrote summary to: path' 或 Error:xxx"""

@tool
def get_target_file_path(source_file: str) -> str:
    """返回计算后的目标路径"""

@tool
def summarize_markdown(content: str, filename: str) -> str:
    """调用 LLM 返回总结内容，或 Error:xxx"""
```

---

## 5. 输出形式

### 5.1 总结文件格式（每个源文件对应一个）

```markdown
## {filename}

### 一句话摘要
[2-3 句概述 main purpose]

### 关键点
- [关键点 1]
- [关键点 2]
- [关键点 3]
- ...

## Source File
`{filename}`
```

### 5.2 Index 文件格式

```markdown
# Markdown Summarization Index

Generated: 2026-04-22T12:00:00.000000+08:00

## File Mappings

| Source File | Target File | Status |
|-------------|-------------|--------|
| `/path/to/source/docs/note.md` | `/path/to/target/docs_summaries/note.md` | success |
| `/path/to/source/readme.md` | `/path/to/target/_summaries/readme.md` | success |
```

### 5.3 终端输出示例

```
Scanning: ./source_markdowns
...
Found 3 files
[1/3] Processing: ./source_markdowns/docs/note.md
  -> ./summarized/docs_summaries/note.md
[2/3] Processing: ./source_markdowns/docs/guide.md
  -> ./summarized/docs_summaries/guide.md
[3/3] Processing: ./source_markdowns/readme.md
  -> ./summarized/_summaries/readme.md

Done! Index: ./summarized/index.md
```

---

## 6. 错误处理

| 场景 | 处理方式 |
|------|---------|
| 源目录不存在 | 打印错误，退出 |
| 文件读取失败 | 记录 `status: read_error`，继续下一个 |
| LLM 调用失败 | 重试 `max_retries` 次，仍失败记录 `status: summarize_error` |
| 写入失败 | 记录 `status: write_error` |
| 目标目录不存在 | 自动创建（`os.makedirs(exist_ok=True)`）|

---

## 7. 环境变量

| 变量名 | 默认值 | 说明 |
|-------|--------|------|
| `SUMMARIZER_SOURCE_DIR` | `./source_markdowns` | 源目录 |
| `SUMMARIZER_TARGET_DIR` | `./summarized` | 目标目录 |
| `SUMMARIZER_LLM_MODEL` | `Qwen3.5-4B-MLX-4bit` | 模型名称 |
| `SUMMARIZER_LLM_BASE_URL` | `http://127.0.0.1:8000/v1` | API 地址 |
| `SUMMARIZER_API_KEY` | `sk-local` | API Key |
| `SUMMARIZER_LLM_TEMPERATURE` | `0` | 温度参数 |
| `SUMMARIZER_MAX_RETRIES` | `2` | 最大重试次数 |

---

## 8. 测试覆盖

| 测试文件 | 测试内容 |
|---------|---------|
| `tests/agent_demo/summarizer/test_tools.py` | 8 个测试用例 |

**测试用例：**
- `TestScanMarkdownFiles::test_finds_markdown_files` - 扫描发现 .md 文件
- `TestScanMarkdownFiles::test_empty_directory` - 空目录返回提示
- `TestReadMarkdownFile::test_reads_file_content` - 读取文件内容
- `TestReadMarkdownFile::test_file_not_found` - 文件不存在返回错误
- `TestWriteSummary::test_writes_file` - 写入文件成功
- `TestGetTargetFilePath::test_computes_target_path_with_subdir` - 子目录映射正确
- `TestGetTargetFilePath::test_computes_target_path_root_file` - 根目录文件映射正确
- `TestGetTools::test_returns_all_tools` - 工具列表包含 5 个工具
