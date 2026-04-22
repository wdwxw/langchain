# Markdown Summarizer Agent

基于 LangChain ReAct Agent 的 Markdown 文件 summarizer。可以扫描指定目录下的所有 Markdown 文件，调用 LLM 接口总结每个文件的核心逻辑，并输出到目标目录。

## 功能特性

- 递归扫描目录下的所有 `.md` 文件
- 调用 LLM 总结 Markdown 内容
- 保持源目录结构到目标目录的映射
- 生成 `index.md` 索引文件，记录源文件与目标文件的对应关系
- 支持 Ollama / OpenAI 兼容 API

## 环境要求

- Python >= 3.11
- LLM 服务（Ollama 或 OpenAI 兼容接口）

## 安装

```bash
# 安装依赖
uv sync

# 或手动安装核心依赖
uv add langchain>=1.2.15 langchain-openai>=1.1.13 python-dotenv>=1.2.2
uv add pytest --dev  # 可选，用于运行测试
```

## 配置

在项目根目录创建 `.env` 文件，或设置环境变量：

```bash
# 源目录（要扫描的 Markdown 文件所在目录）
SUMMARIZER_SOURCE_DIR=./source_markdowns

# 目标目录（总结文件输出目录）
SUMMARIZER_TARGET_DIR=./summarized

# LLM 模型名称
SUMMARIZER_LLM_MODEL=Qwen3.5-4B-MLX-4bit

# LLM API 地址（Ollama 默认 http://localhost:11434）
SUMMARIZER_LLM_BASE_URL=http://127.0.0.1:8000/v1

# API Key（如使用 Ollama 可随意设置）
SUMMARIZER_API_KEY=sk-local

# 温度参数（默认 0）
SUMMARIZER_LLM_TEMPERATURE=0

# 最大重试次数（默认 2）
SUMMARIZER_MAX_RETRIES=2
```

## 使用

### 命令行

```bash
# 使用默认配置（读取环境变量）
python -m agent_demo.summarizer.runner

# 指定源目录和目标目录
python -m agent_demo.summarizer.runner /path/to/source /path/to/target
```

### Python 代码

```python
from agent_demo.summarizer.runner import run_summarization

# 使用默认配置
run_summarization()

# 指定目录
run_summarization(source_dir="./source_markdowns", target_dir="./summarized")
```

### 模块导入

```python
from agent_demo import SummarizerConfig, run_summarization

# SummarizerConfig 可用于类型检查
config = SummarizerConfig(
    source_dir="./source_markdowns",
    target_dir="./summarized",
    llm_model="Qwen3.5-4B-MLX-4bit",
    llm_base_url="http://127.0.0.1:8000/v1",
    llm_temperature=0,
    llm_api_key="sk-local",
    max_retries=2,
)
```

## 输出结构

```
source_markdowns/               summarized/
├── docs/                   →   summarized/docs_summaries/
│   ├── note.md                 note.md
│   └── guide.md                guide.md
├── readme.md              →   summarized/_summaries/
└── index.md                   readme.md
                                index.md  (总索引)
```

### 目录映射规则

| 源文件位置 | 目标文件位置 |
|-----------|-------------|
| `SOURCE/docs/note.md` | `TARGET/docs_summaries/note.md` |
| `SOURCE/readme.md` | `TARGET/_summaries/readme.md` |

### 总结文件格式

每个总结文件包含：

```markdown
## filename.md

### 一句话摘要
[2-3 句概述 main purpose]

### 关键点
- [关键点 1]
- [关键点 2]
- ...

## Source File
`filename.md`
```

### Index 文件格式

```markdown
# Markdown Summarization Index

Generated: 2026-04-22T12:00:00

## File Mappings

| Source File | Target File | Status |
|-------------|-------------|--------|
| `/path/to/source/docs/note.md` | `/path/to/target/docs_summaries/note.md` | success |
```

## 运行测试

```bash
uv run python -m pytest tests/agent_demo/summarizer/test_tools.py -v
```

## 项目结构

```
agent_demo/
├── __init__.py              # 包导出，含 summarizer 相关
├── app.py                   # 原始 Agent demo（参考用）
├── config.py                # 原始配置（参考用）
├── tools.py                 # 原始工具（参考用）
├── middleware.py            # 原始中间件（参考用）
├── research_tool.py        # 原始研究工具（参考用）
└── summarizer/              # ★ 新增的 summarizer 模块
    ├── __init__.py
    ├── config.py            # 配置类 SummarizerConfig
    ├── tools.py            # 5 个 LangChain @tool 函数
    ├── prompts.py          # SUMMARY_PROMPT 和 SYSTEM_PROMPT
    ├── formatter.py        # format_index_markdown, get_target_path
    └── runner.py           # build_summarizer_agent, run_summarization
```

## 故障排除

### LLM 连接失败

1. 确认 LLM 服务正在运行
2. 检查 `SUMMARIZER_LLM_BASE_URL` 是否正确
3. 如使用 Ollama，确保模型已下载：`ollama pull <model-name>`

### 找不到文件

1. 确认 `SUMMARIZER_SOURCE_DIR` 目录存在且包含 `.md` 文件
2. 检查路径是否使用绝对路径

### 总结内容不满意

1. 调整 `SUMMARIZER_LLM_TEMPERATURE`（值越高越有创造性）
2. 修改 `agent_demo/summarizer/prompts.py` 中的 `SUMMARY_PROMPT`
