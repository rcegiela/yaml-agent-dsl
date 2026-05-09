"""Transpile a constrained EBNF dialect into Lark grammar text."""

from __future__ import annotations

import re

_RULE_RE = re.compile(r"^(?P<lhs>\??[A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?P<rhs>.+);$")


def transpile_ebnf_to_lark(text: str) -> str:
    """Convert EBNF-like rules (`=` and trailing `;`) into Lark grammar.

    Supported transforms:
    - `lhs = rhs ;` -> `lhs: rhs`
    - `[x]` -> `(x)?`
    - `{x}` -> `(x)*`
    - unquoted `,` sequence separators are normalized to spaces
    """
    lines: list[str] = []
    for raw_line in text.splitlines():
        line = _strip_comment(raw_line).strip()
        if not line:
            continue
        match = _RULE_RE.match(line)
        if not match:
            lines.append(line)
            continue
        lhs = match.group("lhs")
        rhs = _transpile_expr(match.group("rhs").strip())
        lines.append(f"{lhs}: {rhs}")
    return "\n".join(lines) + "\n"


def _strip_comment(line: str) -> str:
    quote = ""
    out: list[str] = []
    i = 0
    while i < len(line):
        ch = line[i]
        if quote:
            out.append(ch)
            if ch == quote and (i == 0 or line[i - 1] != "\\"):
                quote = ""
            i += 1
            continue
        if ch in {'"', "'"}:
            quote = ch
            out.append(ch)
            i += 1
            continue
        if ch == "/" and i + 1 < len(line) and line[i + 1] == "/":
            break
        out.append(ch)
        i += 1
    return "".join(out)


def _transpile_expr(expr: str) -> str:
    rendered, _ = _render_segment(expr, 0, stop_char=None)
    return " ".join(rendered.split())


def _render_segment(expr: str, start: int, stop_char: str | None) -> tuple[str, int]:
    out: list[str] = []
    i = start
    quote = ""
    while i < len(expr):
        ch = expr[i]
        if quote:
            out.append(ch)
            if ch == quote and expr[i - 1] != "\\":
                quote = ""
            i += 1
            continue
        if stop_char and ch == stop_char:
            return "".join(out), i + 1
        if ch in {'"', "'"}:
            quote = ch
            out.append(ch)
            i += 1
            continue
        if ch == "[":
            inner, i = _render_segment(expr, i + 1, stop_char="]")
            out.append(f"({inner})?")
            continue
        if ch == "{":
            inner, i = _render_segment(expr, i + 1, stop_char="}")
            out.append(f"({inner})*")
            continue
        if ch == ",":
            out.append(" ")
            i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out), i
