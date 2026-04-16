from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass
from typing import Any

import requests
from dotenv import load_dotenv


@dataclass
class CheckResult:
    name: str
    ok: bool
    status_code: int | None
    detail: str
    sample: dict[str, Any] | None = None


def _trim(obj: Any, max_len: int = 400) -> Any:
    if isinstance(obj, str):
        return obj if len(obj) <= max_len else obj[:max_len] + "...(trimmed)"
    if isinstance(obj, list):
        return [_trim(v, max_len=max_len) for v in obj[:5]]
    if isinstance(obj, dict):
        out = {}
        for idx, (k, v) in enumerate(obj.items()):
            if idx >= 20:
                out["..."] = "trimmed"
                break
            out[k] = _trim(v, max_len=max_len)
        return out
    return obj


def _post_chat(
    base_url: str, headers: dict[str, str], body: dict[str, Any], timeout: int = 60
) -> requests.Response:
    url = f"{base_url}/chat/completions"
    return requests.post(url, headers=headers, json=body, timeout=timeout)


def _contains_think(content: str) -> bool:
    return bool(re.search(r"<think>[\s\S]*?</think>", content))


def run_research() -> dict[str, Any]:
    load_dotenv(dotenv_path=".env")

    base_url = os.getenv("OPENAI_BASE_URL", "").rstrip("/")
    model = os.getenv("OPENAI_MODEL", "")
    api_key = os.getenv("OPENAI_API_KEY", "")
    temperature = float(os.getenv("OPENAI_TEMPERATURE", "0"))

    if not base_url or not model:
        raise ValueError("OPENAI_BASE_URL and OPENAI_MODEL are required in .env")

    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    checks: list[CheckResult] = []

    # 1) models endpoint
    try:
        resp = requests.get(f"{base_url}/models", headers=headers, timeout=20)
        ok = resp.status_code == 200
        sample = None
        detail = f"GET /models -> {resp.status_code}"
        if ok:
            try:
                data = resp.json()
                sample = {"ids": [m.get("id") for m in data.get("data", [])[:5]]}
                detail += f", discovered={len(data.get('data', []))}"
            except Exception:
                detail += ", invalid json"
        else:
            detail += f", body={resp.text[:200]}"
        checks.append(CheckResult("models_endpoint", ok, resp.status_code, detail, sample))
    except Exception as exc:
        checks.append(CheckResult("models_endpoint", False, None, f"error={exc!r}"))

    # 2) basic completion
    basic_ok = False
    basic_content = ""
    try:
        resp = _post_chat(
            base_url,
            headers,
            {
                "model": model,
                "messages": [{"role": "user", "content": "reply with exactly: OK"}],
                "temperature": temperature,
            },
        )
        status_ok = resp.status_code == 200
        sample = None
        detail = f"POST /chat/completions -> {resp.status_code}"
        if status_ok:
            payload = resp.json()
            content = payload["choices"][0]["message"].get("content", "")
            basic_content = content
            basic_ok = bool(content)
            sample = {
                "finish_reason": payload["choices"][0].get("finish_reason"),
                "content": content,
            }
            detail += ", got content"
        else:
            detail += f", body={resp.text[:200]}"
        checks.append(CheckResult("basic_completion", status_ok and basic_ok, resp.status_code, detail, _trim(sample)))
    except Exception as exc:
        checks.append(CheckResult("basic_completion", False, None, f"error={exc!r}"))

    # 3) reasoning_split behavior
    try:
        resp = _post_chat(
            base_url,
            headers,
            {
                "model": model,
                "messages": [{"role": "user", "content": "reply with exactly: OK"}],
                "temperature": temperature,
                "extra_body": {"reasoning_split": True},
            },
        )
        ok = resp.status_code == 200
        detail = f"reasoning_split request -> {resp.status_code}"
        sample = None
        if ok:
            payload = resp.json()
            msg = payload["choices"][0]["message"]
            content = msg.get("content", "")
            reasoning_details = msg.get("reasoning_details")
            has_think = _contains_think(content)
            # pass if explicit split field returned OR think block not mixed into content
            split_effective = reasoning_details is not None or not has_think
            ok = bool(split_effective)
            sample = {
                "content": content,
                "has_think_tag": has_think,
                "reasoning_details_present": reasoning_details is not None,
            }
            detail += f", split_effective={split_effective}"
        else:
            detail += f", body={resp.text[:200]}"
        checks.append(CheckResult("reasoning_split", ok, resp.status_code, detail, _trim(sample)))
    except Exception as exc:
        checks.append(CheckResult("reasoning_split", False, None, f"error={exc!r}"))

    # 4) tool_calling behavior (single round capability probe)
    try:
        resp = _post_chat(
            base_url,
            headers,
            {
                "model": model,
                "messages": [
                    {"role": "system", "content": "You must use tools for arithmetic."},
                    {"role": "user", "content": "What is (123 + 456) * 7? Use tool."},
                ],
                "temperature": 0,
                "tools": [
                    {
                        "type": "function",
                        "function": {
                            "name": "calculator",
                            "description": "Evaluate an arithmetic expression and return the result.",
                            "parameters": {
                                "type": "object",
                                "properties": {
                                    "expression": {"type": "string"},
                                },
                                "required": ["expression"],
                            },
                        },
                    }
                ],
                "tool_choice": "auto",
            },
        )
        ok = resp.status_code == 200
        detail = f"tool_call probe -> {resp.status_code}"
        sample = None
        if ok:
            payload = resp.json()
            msg = payload["choices"][0]["message"]
            tool_calls = msg.get("tool_calls")
            has_tool_calls = isinstance(tool_calls, list) and len(tool_calls) > 0
            ok = has_tool_calls
            sample = {
                "tool_calls": tool_calls,
                "content": msg.get("content"),
                "finish_reason": payload["choices"][0].get("finish_reason"),
            }
            detail += f", has_tool_calls={has_tool_calls}"
        else:
            detail += f", body={resp.text[:200]}"
        checks.append(CheckResult("tool_calling", ok, resp.status_code, detail, _trim(sample)))
    except Exception as exc:
        checks.append(CheckResult("tool_calling", False, None, f"error={exc!r}"))

    summary = {
        "base_url": base_url,
        "model": model,
        "api_key_set": bool(api_key),
        "basic_content_has_think": _contains_think(basic_content),
        "checks": [asdict(c) for c in checks],
    }
    return summary


def main() -> None:
    summary = run_research()
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

