from __future__ import annotations

import json
import re
from typing import Any

from langchain.agents.middleware import AgentMiddleware


def _to_jsonable(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        try:
            return value.model_dump()
        except Exception:
            pass
    if isinstance(value, dict):
        return {k: _to_jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_to_jsonable(v) for v in value]
    return value


class ResponseProbeMiddleware(AgentMiddleware):
    """Print the raw model response shape after each model step."""

    def __init__(self, enabled: bool = False) -> None:
        self.enabled = enabled

    def after_model(self, state, runtime):  # type: ignore[override]
        if not self.enabled:
            return None

        messages = state.get("messages", [])
        if not messages:
            return None

        last = messages[-1]
        payload = _to_jsonable(last)
        print("\n[ResponseProbeMiddleware] last model message:")
        print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))
        return None


def strip_think_blocks(text: str) -> str:
    cleaned = re.sub(r"<think>[\s\S]*?</think>", "", text).strip()
    return cleaned if cleaned else text.strip()


class ToolTraceMiddleware(AgentMiddleware):
    """Print concise tool-call traces instead of raw model payloads."""

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled

    def wrap_tool_call(self, request, handler):  # type: ignore[override]
        if self.enabled:
            name = request.tool_call.get("name")
            args = request.tool_call.get("args")
            print(f"[Tool] call: {name} args={json.dumps(args, ensure_ascii=False)}")

        result = handler(request)

        if self.enabled:
            content = getattr(result, "content", result)
            if isinstance(content, list):
                content = " ".join(str(x) for x in content)
            print(f"[Tool] result: {strip_think_blocks(str(content))}")
        return result
