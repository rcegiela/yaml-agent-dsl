"""AST nodes for the restricted key-hierarchy grammar language."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Union


@dataclass(frozen=True, slots=True)
class Rule:
    name: str
    expr: "Expr"


@dataclass(frozen=True, slots=True)
class Ref:
    name: str


@dataclass(frozen=True, slots=True)
class Field:
    key: str
    value: "Expr"


@dataclass(frozen=True, slots=True)
class OptionalExpr:
    expr: "Expr"


@dataclass(frozen=True, slots=True)
class SequenceExpr:
    items: tuple["Expr", ...]


@dataclass(frozen=True, slots=True)
class AlternativeExpr:
    options: tuple["Expr", ...]


@dataclass(frozen=True, slots=True)
class ListOf:
    item: "Expr"


@dataclass(frozen=True, slots=True)
class MapOf:
    key_type: str
    value_type: "Expr"


@dataclass(frozen=True, slots=True)
class Primitive:
    name: str


Expr = Union[
    Ref,
    Field,
    OptionalExpr,
    SequenceExpr,
    AlternativeExpr,
    ListOf,
    MapOf,
    Primitive,
]
