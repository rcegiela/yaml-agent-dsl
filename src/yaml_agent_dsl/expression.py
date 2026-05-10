"""Expression validation and minimal expression evaluation."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from lark import Lark

from yaml_agent_dsl.ebnf_transpiler import transpile_ebnf_to_lark

_EXPR_RE = re.compile(r"^\s*(?<!\\)\{\{(?P<body>.*)\}\}\s*$", re.DOTALL)
_INLINE_EXPR_RE = re.compile(r"(?<!\\)\{\{(?P<body>.*?)\}\}", re.DOTALL)
_REF_RE = re.compile(r"^(input|state|steps|context|env|args)\.[A-Za-z0-9_.-]+$")
_EXPR_GRAMMAR_SOURCE_PATH = Path(__file__).resolve().parents[2] / "grammars" / "expression.ebnf"
_EXPR_PARSER = Lark(
    transpile_ebnf_to_lark(_EXPR_GRAMMAR_SOURCE_PATH.read_text(encoding="utf-8")),
    parser="lalr",
)


class ExpressionError(ValueError):
    """Raised when an expression is syntactically invalid."""


def _unescape_template_markers(value: str) -> str:
    """Turn escaped template markers into literal braces."""
    return value.replace(r"\{{", "{{").replace(r"\}}", "}}")


def is_expression(value: Any) -> bool:
    return isinstance(value, str) and _EXPR_RE.match(value) is not None


def has_template_expressions(value: Any) -> bool:
    return isinstance(value, str) and _INLINE_EXPR_RE.search(value) is not None


def expression_body(value: str) -> str:
    match = _EXPR_RE.match(value)
    if not match:
        raise ExpressionError(f"Not an expression: {value!r}")
    return match.group("body").strip()


def validate_expression(value: str) -> None:
    """Validate a {{ ... }} expression with the expression grammar."""
    try:
        _EXPR_PARSER.parse(expression_body(value))
    except Exception as exc:  # pragma: no cover - exact Lark exception varies
        raise ExpressionError(f"Invalid expression {value!r}: {exc}") from exc


def validate_template(value: str) -> None:
    """Validate all {{ ... }} expressions embedded in a larger string."""
    for match in _INLINE_EXPR_RE.finditer(value):
        validate_expression("{{" + match.group("body") + "}}")


def resolve_path(path: str, scope: dict[str, Any]) -> Any:
    """Resolve simple dotted paths such as state.transcript or steps.ask.output."""
    current: Any = scope
    for part in path.split("."):
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            raise KeyError(f"Cannot resolve path segment {part!r} in {path!r}")
    return current


def set_path(path: str, scope: dict[str, Any], value: Any) -> None:
    """Set a dotted path inside a nested dict scope."""
    parts = path.split(".")
    current = scope
    for part in parts[:-1]:
        current = current.setdefault(part, {})
        if not isinstance(current, dict):
            raise TypeError(f"Cannot set nested path through non-dict segment {part!r}")
    current[parts[-1]] = value


def render_template(value: str, scope: dict[str, Any]) -> str:
    """Render {{ ... }} references embedded in a larger string."""
    validate_template(value)

    def replace(match: re.Match[str]) -> str:
        body = match.group("body").strip()
        if _REF_RE.match(body):
            return str(resolve_path(body, scope))
        return str(_literal_or_ref(body, scope))

    rendered = _INLINE_EXPR_RE.sub(replace, value)
    return _unescape_template_markers(rendered)


def render_value(value: Any, scope: dict[str, Any]) -> Any:
    """Render expressions in values.

    Direct expressions preserve type, e.g. {{ input.count }} can return an int.
    Embedded templates always render to strings.
    """
    if isinstance(value, str) and is_expression(value):
        body = expression_body(value)
        if _REF_RE.match(body):
            return resolve_path(body, scope)
        return _literal_or_ref(body, scope)
    if isinstance(value, str) and has_template_expressions(value):
        return render_template(value, scope)
    if isinstance(value, str):
        return _unescape_template_markers(value)
    if isinstance(value, list):
        return [render_value(item, scope) for item in value]
    if isinstance(value, dict):
        return {key: render_value(item, scope) for key, item in value.items()}
    return value


def eval_condition(value: str, scope: dict[str, Any]) -> bool:
    """Evaluate a small safe subset of expressions used by if/until.

    Supports direct booleans and simple comparisons between resolved references
    and scalar literals. This deliberately avoids eval().
    """
    validate_expression(value)
    body = expression_body(value)
    if body in {"true", "false"}:
        return body == "true"

    for op in ["==", "!=", "<=", ">=", "<", ">"]:
        if op in body:
            left_raw, right_raw = [part.strip() for part in body.split(op, 1)]
            left = _literal_or_ref(left_raw, scope)
            right = _literal_or_ref(right_raw, scope)
            if op == "==":
                return left == right
            if op == "!=":
                return left != right
            if op == "<=":
                return left <= right
            if op == ">=":
                return left >= right
            if op == "<":
                return left < right
            if op == ">":
                return left > right
    resolved = _literal_or_ref(body, scope)
    return bool(resolved)


def _literal_or_ref(text: str, scope: dict[str, Any]) -> Any:
    if _REF_RE.match(text):
        return resolve_path(text, scope)
    if text.startswith('"') and text.endswith('"'):
        return text[1:-1]
    if text == "true":
        return True
    if text == "false":
        return False
    if text == "null":
        return None
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        return text
