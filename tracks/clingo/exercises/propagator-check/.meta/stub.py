"""propagator-check: tu primer propagador.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/propagator-check
"""
from __future__ import annotations

from typing import Optional

import clingo
from clingo import PropagatorCheckMode


def solver_literals(program: str, name: str, arity: int) -> dict[str, int]:
    """Devuelve {str(átomo): literal de solver} para los átomos `name/arity` del programa."""
    raise NotImplementedError("Tarea 1: implementa solver_literals")


class AtMostK:
    """Propagador que rechaza las asignaciones con más de `k` átomos `name/arity` verdaderos.

    Atributos que los tests consultan:
      total_checks    número de llamadas a check con la asignación total
      partial_checks  número de llamadas a check con la asignación parcial
    """

    def __init__(self, name: str, arity: int, k: int, mode: Optional[PropagatorCheckMode] = None) -> None:
        raise NotImplementedError("Tarea 2: implementa AtMostK.__init__")

    def init(self, init: clingo.PropagateInit) -> None:
        raise NotImplementedError("Tarea 2: implementa AtMostK.init")

    def check(self, control: clingo.PropagateControl) -> None:
        raise NotImplementedError("Tarea 2: implementa AtMostK.check")


def solve_at_most(program: str, name: str, arity: int, k: int, threads: int = 1) -> list[list[str]]:
    """Todos los answer sets (átomos visibles, ordenados) con como mucho `k` átomos `name/arity`."""
    raise NotImplementedError("Tarea 4: implementa solve_at_most")
