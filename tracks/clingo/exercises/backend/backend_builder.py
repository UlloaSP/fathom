"""backend: programas ground sin texto.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/backend
"""
from __future__ import annotations

from typing import Iterable

import clingo


def choose_subsets(names: list[str]) -> list[list[str]]:
    """Construye con el backend el equivalente de `{ n1; n2; ... }.` y
    devuelve todos sus answer sets (listas ordenadas, lista exterior ordenada)."""
    raise NotImplementedError("Tarea 1: implementa choose_subsets")


def reachable(edges: Iterable[tuple[int, int]], start: int) -> list[int]:
    """Nodos alcanzables desde `start` siguiendo `edges`, en orden creciente.

    Escribe con el backend las reglas ground de reach/1."""
    raise NotImplementedError("Tarea 2: implementa reachable")


def at_least(names: list[str], k: int) -> list[list[str]]:
    """Answer sets de `{ n1; ...; nm }` con al menos `k` átomos verdaderos."""
    raise NotImplementedError("Tarea 3: implementa at_least")


def cheapest(costs: dict[str, int], k: int) -> tuple[list[str], int]:
    """Elige al menos `k` elementos minimizando la suma de sus costes.

    Devuelve (elegidos ordenados, coste). Lanza ValueError si es imposible."""
    raise NotImplementedError("Tarea 4: implementa cheapest")


def forbid(program: str, atoms: list[str]) -> list[list[str]]:
    """Answer sets de `program` en los que ninguno de `atoms` es verdadero.

    Las prohibiciones se añaden con el backend después del grounding. Los
    átomos que no existen en el programa ground se ignoran."""
    raise NotImplementedError("Tarea 5: implementa forbid")
