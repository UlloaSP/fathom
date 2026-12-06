"""Solución de referencia de symbol-anatomy."""
from __future__ import annotations

from typing import Any, NamedTuple

from clingo import Symbol, SymbolType, parse_term


class Term(NamedTuple):
    """Un término funcional (constante o función con argumentos) en Python."""

    name: str
    args: tuple = ()
    negative: bool = False


def kind(symbol: Symbol) -> str:
    t = symbol.type
    if t == SymbolType.Number:
        return "number"
    if t == SymbolType.String:
        return "string"
    if t == SymbolType.Infimum:
        return "infimum"
    if t == SymbolType.Supremum:
        return "supremum"
    # SymbolType.Function agrupa tres formas distintas.
    if symbol.name == "":
        return "tuple"
    if not symbol.arguments:
        return "constant"
    return "function"


def to_python(symbol: Symbol) -> Any:
    k = kind(symbol)
    if k == "number":
        return symbol.number
    if k == "string":
        return symbol.string
    if k == "infimum":
        return float("-inf")
    if k == "supremum":
        return float("inf")
    args = tuple(to_python(a) for a in symbol.arguments)
    if k == "tuple":
        return args
    return Term(symbol.name, args, symbol.negative)


def sort_like_clingo(terms: list[str]) -> list[str]:
    return [str(s) for s in sorted(parse_term(t) for t in terms)]


def unique(terms: list[str]) -> list[str]:
    seen: set[Symbol] = set()
    result: list[str] = []
    for text in terms:
        symbol = parse_term(text)
        if symbol not in seen:
            seen.add(symbol)
            result.append(str(symbol))
    return result
