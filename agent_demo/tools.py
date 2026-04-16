from __future__ import annotations

import ast
from datetime import datetime
from zoneinfo import ZoneInfo

from langchain_core.tools import tool

_ALLOWED_BIN_OPS = {
    ast.Add: lambda a, b: a + b,
    ast.Sub: lambda a, b: a - b,
    ast.Mult: lambda a, b: a * b,
    ast.Div: lambda a, b: a / b,
    ast.FloorDiv: lambda a, b: a // b,
    ast.Mod: lambda a, b: a % b,
    ast.Pow: lambda a, b: a**b,
}

_ALLOWED_UNARY_OPS = {
    ast.UAdd: lambda a: +a,
    ast.USub: lambda a: -a,
}


def _safe_eval(expr: str) -> float:
    node = ast.parse(expr, mode="eval")

    def _eval(n: ast.AST) -> float:
        if isinstance(n, ast.Expression):
            return _eval(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return float(n.value)
        if isinstance(n, ast.BinOp) and type(n.op) in _ALLOWED_BIN_OPS:
            return _ALLOWED_BIN_OPS[type(n.op)](_eval(n.left), _eval(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _ALLOWED_UNARY_OPS:
            return _ALLOWED_UNARY_OPS[type(n.op)](_eval(n.operand))
        raise ValueError("Unsupported expression")

    return _eval(node)


@tool
def calculator(expression: str) -> str:
    """Evaluate a math expression. Use only numbers and + - * / // % ** ()."""
    try:
        value = _safe_eval(expression)
    except Exception as exc:
        return f"calculation error: {exc}"

    if value.is_integer():
        return str(int(value))
    return str(value)


@tool
def current_time(timezone: str = "Asia/Shanghai") -> str:
    """Get current time in the specified IANA timezone, e.g. Asia/Shanghai or UTC."""
    try:
        now = datetime.now(ZoneInfo(timezone))
    except Exception as exc:
        return f"time error: {exc}"

    return now.isoformat()


def get_tools() -> list:
    return [calculator, current_time]
