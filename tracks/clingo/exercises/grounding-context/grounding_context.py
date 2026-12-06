"""grounding-context: funciones de Python dentro del grounding.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/grounding-context
"""
from __future__ import annotations

from typing import Any, Callable, Optional

import clingo


class MathContext:
    """Contexto con funciones para usar como @gcd, @divisors y @words."""

    def gcd(self, a: clingo.Symbol, b: clingo.Symbol) -> clingo.Symbol:
        raise NotImplementedError("Tarea 1: implementa MathContext.gcd")

    def divisors(self, n: clingo.Symbol) -> list[clingo.Symbol]:
        raise NotImplementedError("Tarea 1: implementa MathContext.divisors")

    def words(self, s: clingo.Symbol) -> list[clingo.Symbol]:
        raise NotImplementedError("Tarea 1: implementa MathContext.words")


def to_symbol(value: Any) -> clingo.Symbol:
    """Convierte int, str, tuple o Symbol en Symbol. Otro tipo: TypeError."""
    raise NotImplementedError("Tarea 2: implementa to_symbol")


class PyContext:
    """Contexto construido a partir de funciones de Python normales.

    PyContext(double=lambda x: 2 * x) permite escribir @double(21) en el
    programa: los argumentos llegan convertidos a int/str y el resultado se
    convierte de vuelta a Symbol (una lista se convierte en varios símbolos).
    """

    def __init__(self, **functions: Callable[..., Any]) -> None:
        raise NotImplementedError("Tarea 2: implementa PyContext")


def undefined_functions(program: str) -> list[str]:
    """Nombres de las @funciones que el programa usa sin que nadie las defina.

    Instancia `program` sin contexto y devuelve, ordenados y sin repetir,
    los nombres que clingo informa como no encontrados.
    """
    raise NotImplementedError("Tarea 3: implementa undefined_functions")


def ground_with_script(program: str, context: Optional[object] = None) -> list[list[str]]:
    """Instancia un programa que puede contener #script (python) y lo resuelve.

    Devuelve todos los answer sets (listas ordenadas de símbolos visibles),
    ordenados. Si se pasa `context`, se usa en el grounding.
    """
    raise NotImplementedError("Tarea 4: implementa ground_with_script")
