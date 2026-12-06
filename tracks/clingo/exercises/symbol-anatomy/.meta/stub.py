"""symbol-anatomy: anatomía de un símbolo.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/symbol-anatomy
"""
from __future__ import annotations

from typing import Any, NamedTuple

from clingo import Symbol, SymbolType, parse_term


class Term(NamedTuple):
    """Un término funcional (constante o función con argumentos) en Python.

    Ya está hecho: úsalo en la tarea 2.
    """

    name: str
    args: tuple = ()
    negative: bool = False


def kind(symbol: Symbol) -> str:
    """Clasifica el símbolo.

    Devuelve "number", "string", "infimum", "supremum", "tuple",
    "constant" o "function".
    """
    raise NotImplementedError("Tarea 1: implementa kind")


def to_python(symbol: Symbol) -> Any:
    """Convierte el símbolo, recursivamente, en un valor de Python."""
    raise NotImplementedError("Tarea 2: implementa to_python")


def sort_like_clingo(terms: list[str]) -> list[str]:
    """Ordena términos escritos en sintaxis ASP según el orden de clingo.

    Devuelve cada término en la forma en que lo imprime clingo.
    """
    raise NotImplementedError("Tarea 3: implementa sort_like_clingo")


def unique(terms: list[str]) -> list[str]:
    """Elimina los términos que denotan el mismo símbolo que otro anterior.

    Conserva la primera aparición y el orden original, en la forma en que
    clingo imprime cada término.
    """
    raise NotImplementedError("Tarea 4: implementa unique")
