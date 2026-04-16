from __future__ import annotations

import os

from langchain.agents import create_agent
from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI

from agent_demo.config import load_config
from agent_demo.middleware import ResponseProbeMiddleware, ToolTraceMiddleware, strip_think_blocks
from agent_demo.tools import get_tools

SYSTEM_PROMPT = (
    "You are a ReAct-style helpful assistant. "
    "Think step-by-step internally, use tools when useful, and provide concise final answers in Chinese."
)


def _resolve_provider(provider: str, base_url: str) -> str:
    if provider in {"openai", "anthropic"}:
        return provider
    if "anthropic" in base_url.lower():
        return "anthropic"
    return "openai"


def build_agent(enable_response_probe: bool | None = None):
    cfg = load_config()
    if enable_response_probe is None:
        enable_response_probe = os.getenv("AGENT_DEBUG_RAW_RESPONSE", "0") == "1"
    enable_tool_trace = os.getenv("AGENT_SHOW_TOOL_TRACE", "1") == "1"
    provider = _resolve_provider(cfg.provider, cfg.base_url)

    if provider == "anthropic":
        model = ChatAnthropic(
            api_key=cfg.api_key,
            model_name=cfg.model,
            base_url=cfg.base_url,
            temperature=cfg.temperature,
        )
    else:
        model = ChatOpenAI(
            api_key=cfg.api_key,
            model=cfg.model,
            base_url=cfg.base_url,
            temperature=cfg.temperature,
            extra_body={"reasoning_split": cfg.reasoning_split},
        )
    middleware = [
        ToolTraceMiddleware(enabled=enable_tool_trace),
        ResponseProbeMiddleware(enabled=enable_response_probe),
    ]
    return create_agent(
        model=model,
        tools=get_tools(),
        system_prompt=SYSTEM_PROMPT,
        middleware=middleware,
    )


def ask(agent, user_input: str) -> str:
    result = agent.invoke({"messages": [{"role": "user", "content": user_input}]})
    messages = result.get("messages", [])
    if not messages:
        return ""

    last = messages[-1]
    content = getattr(last, "content", "")
    if isinstance(content, str):
        return strip_think_blocks(content)

    if isinstance(content, list):
        text_parts = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                text_parts.append(block.get("text", ""))
        return strip_think_blocks("\n".join(p for p in text_parts if p))

    return strip_think_blocks(str(content))


def ask_raw(agent, user_input: str) -> dict:
    """Return the raw agent.invoke(...) result for response-structure debugging."""
    return agent.invoke({"messages": [{"role": "user", "content": user_input}]})


def run_cli() -> None:
    agent = build_agent()
    print("LangChain ReAct Agent demo started. 输入 exit 退出。")
    while True:
        user_input = input("\nYou> ").strip()
        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit"}:
            print("Bye")
            break

        try:
            answer = ask(agent, user_input)
            print(f"Agent> {answer}")
        except Exception as exc:
            print(f"Agent error> {exc}")
