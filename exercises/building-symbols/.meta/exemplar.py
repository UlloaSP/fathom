"""Solución de referencia de building-symbols."""
from __future__ import annotations

import math
import re
from typing import Any, Iterable, NamedTuple

from clingo import Function, Infimum, Number, String, Supremum, Symbol, Tuple_

# Gramática de los identificadores de gringo, comprobada contra parse_term.
_IDENTIFIER = re.compile(r"[_']*[a-z][A-Za-z0-9_']*")


class Term(NamedTuple):
    name: str
    args: tuple = ()
    negative: bool = False


def is_identifier(name: str) -> bool:
    return bool(_IDENTIFIER.fullmatch(name)) and name != "not"


def checked_function(name: str, args: Iterable[Any] = (), negative: bool = False) -> Symbol:
    if not is_identifier(name):
        raise ValueError(f"{name!r} no es un identificador válido de ASP")
    return Function(name, [to_symbol(a) for a in args], not negative)


def to_symbol(value: Any) -> Symbol:
    # bool es subclase de int: hay que descartarlo antes, o True se volvería 1.
    if isinstance(value, bool):
        raise TypeError("los booleanos no tienen equivalente directo en ASP")
    if isinstance(value, int):
        return Number(value)  # fuera de 32 bits, Number lanza OverflowError
    if isinstance(value, str):
        return String(value)
    if isinstance(value, Term):
        return checked_function(value.name, value.args, value.negative)
    if isinstance(value, tuple):
        return Tuple_([to_symbol(v) for v in value])
    if isinstance(value, float) and math.isinf(value):
        return Supremum if value > 0 else Infimum
    raise TypeError(f"no sé convertir {type(value).__name__} en un símbolo")


def facts(predicate: str, rows: Iterable[tuple]) -> str:
    return "\n".join(f"{checked_function(predicate, row)}." for row in rows)


def min_max(values: Iterable[Any]) -> tuple[Symbol, Symbol]:
    symbols = [to_symbol(v) for v in values]
    if not symbols:
        # Los elementos neutros, igual que #min y #max sobre un conjunto vacío.
        return Supremum, Infimum
    return min(symbols), max(symbols)
