"""Parser for the restricted schema-friendly key-hierarchy grammar."""

from __future__ import annotations

from pathlib import Path

from lark import Lark, Transformer

from yaml_agent_dsl.ebnf_transpiler import transpile_ebnf_to_lark
from yaml_agent_dsl.key_grammar_ast import (
    AlternativeExpr,
    Expr,
    Field,
    ListOf,
    MapOf,
    OptionalExpr,
    Primitive,
    Ref,
    Rule,
    SequenceExpr,
)

_GRAMMAR_SOURCE_PATH = Path(__file__).resolve().parents[2] / "grammars" / "key_grammar_parser.ebnf"


class _AstBuilder(Transformer):
    def start(self, items: list[Rule]) -> list[Rule]:
        return items

    def rule(self, items) -> Rule:
        return Rule(name=str(items[0]), expr=items[1])

    def ref(self, items) -> Ref:
        return Ref(str(items[0]))

    def primitive(self, items) -> Primitive:
        return Primitive(str(items[0]))

    def literal(self, items) -> Primitive:
        return Primitive(str(items[0])[1:-1])

    def field(self, items) -> Field:
        return Field(key=str(items[0])[1:-1], value=items[1])

    def optional(self, items) -> OptionalExpr:
        return OptionalExpr(items[0])

    def list_of(self, items) -> ListOf:
        return ListOf(items[0])

    def map_of(self, items) -> MapOf:
        return MapOf(key_type=str(items[0]), value_type=items[1])

    def sequence(self, items) -> Expr:
        return items[0] if len(items) == 1 else SequenceExpr(tuple(items))

    def alternative(self, items) -> Expr:
        return items[0] if len(items) == 1 else AlternativeExpr(tuple(items))


_PARSER = Lark(
    transpile_ebnf_to_lark(_GRAMMAR_SOURCE_PATH.read_text(encoding="utf-8")),
    parser="lalr",
    maybe_placeholders=False,
)


def parse_key_grammar(text: str) -> dict[str, Rule]:
    """Parse key hierarchy grammar text into rule ASTs keyed by rule name."""
    tree = _PARSER.parse(text)
    rules = _AstBuilder().transform(tree)
    return {rule.name: rule for rule in rules}
