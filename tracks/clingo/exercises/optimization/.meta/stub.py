"""optimization: el mejor answer set y sus vecinos.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/optimization
"""
from __future__ import annotations

from typing import Optional

import clingo


def optimum(program: str) -> Optional[dict]:
    """Un answer set óptimo: {"cost": [...], "atoms": [...], "proven": bool}.

    Devuelve None si el programa no tiene answer sets.
    """
    raise NotImplementedError("Tarea 1: implementa optimum")


def all_optimal(program: str) -> list[list[str]]:
    """Todos los answer sets óptimos (listas ordenadas de cadenas), ordenados."""
    raise NotImplementedError("Tarea 2: implementa all_optimal")


def cost_trace(program: str) -> list[list[int]]:
    """El coste de cada modelo que reporta clingo mientras optimiza, en orden."""
    raise NotImplementedError("Tarea 3: implementa cost_trace")


def models_within(program: str, bound: list[int]) -> list[list[str]]:
    """Todos los answer sets cuyo coste no supera `bound`, ordenados."""
    raise NotImplementedError("Tarea 4: implementa models_within")


def knapsack(items: dict[str, tuple[int, int]], capacity: int) -> tuple[int, list[str]]:
    """Problema de la mochila: items es {nombre: (peso, valor)}.

    Devuelve (valor máximo, lista ordenada de nombres elegidos).
    """
    raise NotImplementedError("Tarea 5: implementa knapsack")
