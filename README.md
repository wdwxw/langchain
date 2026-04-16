# LangChain ReAct Agent Demo (uv, Python 3.11)

一个可直接运行的 LangChain Agent demo，支持 OpenAI 官方和所有兼容 OpenAI API 结构的厂商。

## 1) 环境准备

```bash
uv sync
cp .env.example .env
```

然后修改 `.env`:

- `OPENAI_API_KEY`: 可填任意占位值（本地兼容服务通常不强校验）
- `OPENAI_BASE_URL`: OpenAI 或兼容厂商 base url（默认 `http://127.0.0.1:8000/v1`）
- `OPENAI_MODEL`: 模型名（默认 `Qwen3.5-4B-MLX-4bit`）
- `LLM_PROVIDER`: `auto/openai/anthropic`（默认 `auto`，会按 `base_url` 自动判断）
- `OPENAI_TEMPERATURE`: 温度（默认 `0`）
- `OPENAI_REASONING_SPLIT`: 是否启用 `extra_body.reasoning_split`（默认 `1`）
- `AGENT_SHOW_TOOL_TRACE`: 是否显示工具调用与结果日志（默认 `1`）
- `AGENT_DEBUG_RAW_RESPONSE`: 是否打印原始模型响应结构（默认 `0`）

## 2) 运行 Demo

```bash
uv run python main.py
```

示例输入：

- `请计算 (23 + 19) * 7`
- `现在上海时间几点？`

## 3) 功能测试

```bash
uv run python tests/functional_test.py
```

说明：

- 始终会执行离线 smoke 测试（工具、agent 构建）
- 如果设置了 `OPENAI_API_KEY`，会额外执行在线联调测试

## 4) 查看原始响应结构（Middleware）

默认只显示对话与工具结果。若要打印最后一条模型消息原始结构，临时开启：

```bash
AGENT_DEBUG_RAW_RESPONSE=1 uv run python main.py
```

或者在代码中获取完整 `agent.invoke(...)` 原始返回：

```python
from agent_demo.app import build_agent, ask_raw

agent = build_agent(enable_response_probe=True)
raw = ask_raw(agent, "请计算 (123+456)*7")
print(raw)
```

## 5) 一键调研兼容能力

运行调研脚本，自动输出以下能力报告：

- `/models` 可用性
- `/chat/completions` 基础对话
- `reasoning_split` 是否生效
- `tools/tool_calls` 是否生效

```bash
uv run python -m agent_demo.research_tool
```

## 目录结构

- `agent_demo/config.py`: 环境变量配置读取
- `agent_demo/tools.py`: 自定义工具（计算器、时区时间）
- `agent_demo/app.py`: Agent 构建与 CLI 交互
- `tests/functional_test.py`: 功能测试
