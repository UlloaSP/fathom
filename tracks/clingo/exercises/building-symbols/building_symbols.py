"""building-symbols: construir símbolos.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/building-symbols
"""
from __future__ import annotations

from typing import Any, Iterable, NamedTuple

from clingo import Function, Infimum, Number, String, Supremum, Symbol, Tuple_


class Term(NamedTuple):
    """Un término funcional en Python. Ya está hecho."""

    name: str
    args: tuple = ()
    negative: bool = False


def to_symbol(value: Any) -> Symbol:
    """Convierte un valor de Python en un Symbol de clingo (tarea 1)."""
    raise NotImplementedError("Tarea 1: implementa to_symbol")


def is_identifier(name: str) -> bool:
    """True si `name` puede escribirse en un programa como constante o
    nombre de función (tarea 2)."""
    raise NotImplementedError("Tarea 2: implementa is_identifier")


def checked_function(name: str, args: Iterable[Any] = (), negative: bool = False) -> Symbol:
    """Como clingo.Function, pero valida el nombre y convierte los
    argumentos con to_symbol (tarea 2)."""
    raise NotImplementedError("Tarea 2: implementa checked_function")


def facts(predicate: str, rows: Iterable[tuple]) -> str:
    """Genera el texto de un hecho por fila, uno por línea (tarea 3)."""
    raise NotImplementedError("Tarea 3: implementa facts")


def min_max(values: Iterable[Any]) -> tuple[Symbol, Symbol]:
    """Devuelve (mínimo, máximo) de los valores como símbolos, con el mismo
    resultado que darían #min y #max de clingo (tarea 4)."""
    raise NotImplementedError("Tarea 4: implementa min_max")
