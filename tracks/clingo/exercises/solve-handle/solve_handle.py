"""solve-handle: controlar la búsqueda desde Python.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/solve-handle
"""
from __future__ import annotations

import threading
from typing import Callable, Iterator, Optional

import clingo


def first_n_models(program: str, n: int) -> list[list[str]]:
    """Los primeros `n` modelos que encuentre clingo, sin calcular el resto.

    Cada modelo es una lista ordenada de cadenas (símbolos visibles).
    """
    raise NotImplementedError("Tarea 1: implementa first_n_models")


def find_first(
    program: str, predicate: Callable[[list[str]], bool]
) -> tuple[Optional[list[str]], bool]:
    """Busca el primer modelo que cumpla `predicate` y detiene la búsqueda.

    Devuelve (modelo o None, si la búsqueda llegó a agotarse).
    """
    raise NotImplementedError("Tarea 2: implementa find_first")


def solve_with_timeout(program: str, seconds: float) -> str:
    """Busca un modelo como mucho durante `seconds` segundos.

    Devuelve "SAT", "UNSAT" o "UNKNOWN".
    """
    raise NotImplementedError("Tarea 3: implementa solve_with_timeout")


def iter_models(program: str) -> Iterator[list[str]]:
    """Generador perezoso de modelos: calcula cada uno solo cuando se pide."""
    raise NotImplementedError("Tarea 4: implementa iter_models")


def interrupt_after(program: str, seconds: float) -> dict:
    """Resuelve de forma bloqueante, pero interrumpe desde otro hilo a los `seconds`.

    Devuelve {"result": "SAT" | "UNSAT" | "UNKNOWN", "interrupted": bool}.
    """
    raise NotImplementedError("Tarea 5: implementa interrupt_after")
