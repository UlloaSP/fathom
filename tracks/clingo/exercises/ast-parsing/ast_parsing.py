"""ast-parsing: leer programas como árboles.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/ast-parsing
"""
from __future__ import annotations

from clingo import ast  # noqa: F401  (lo vas a necesitar)


def statement_types(program: str) -> list[str]:
    """Devuelve el nombre del tipo de cada sentencia, en orden ("Rule", "Program"...)."""
    raise NotImplementedError("Tarea 1: implementa statement_types")


def occurrences(program: str, name: str) -> list[tuple[int, int]]:
    """Devuelve (línea, columna) de cada átomo cuyo predicado se llama `name`, ordenado."""
    raise NotImplementedError("Tarea 2: implementa occurrences")


def signatures(program: str) -> dict[str, set[str]]:
    """Devuelve {"head": {...}, "body": {...}} con firmas tipo "p/2" o "-q/1"."""
    raise NotImplementedError("Tarea 3: implementa signatures")


def rule_variables(program: str) -> list[list[str]]:
    """Para cada regla, la lista ordenada de nombres de variable (sin "_")."""
    raise NotImplementedError("Tarea 4: implementa rule_variables")
