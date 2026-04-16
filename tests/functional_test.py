from __future__ import annotations

import pathlib
import sys
import os

from langchain_openai import ChatOpenAI

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from agent_demo.tools import calculator, current_time


def test_tools() -> None:
    calc_ok = calculator.invoke({"expression": "(2 + 3) * 4"})
    assert calc_ok == "20", f"unexpected calculator result: {calc_ok}"

    calc_err = calculator.invoke({"expression": "__import__('os').system('rm -rf /')"})
    assert calc_err.startswith("calculation error:"), f"unexpected calculator error result: {calc_err}"

    now = current_time.invoke({"timezone": "Asia/Shanghai"})
    assert "T" in now, f"unexpected time format: {now}"


def test_agent_build_smoke() -> None:
    model = ChatOpenAI(
        api_key=os.getenv("OPENAI_API_KEY", "sk-local"),
        base_url=os.getenv("OPENAI_BASE_URL", "http://127.0.0.1:8000/v1"),
        model=os.getenv("OPENAI_MODEL", "Qwen3.5-4B-MLX-4bit"),
        temperature=0,
    )

    from langchain.agents import create_agent
    from agent_demo.tools import get_tools

    agent = create_agent(model=model, tools=get_tools(), system_prompt="You are helpful")
    assert agent is not None


def test_optional_online() -> None:
    if not os.getenv("OPENAI_API_KEY"):
        print("[skip] OPENAI_API_KEY not set, skip online integration test")
        return

    from agent_demo.app import build_agent, ask

    agent = build_agent()
    answer = ask(agent, "请用工具计算 12*(7+5) 的结果")
    assert isinstance(answer, str) and answer.strip(), "empty answer"


if __name__ == "__main__":
    test_tools()
    test_agent_build_smoke()
    test_optional_online()
    print("functional tests passed")
