"""propagator-propagate: un all-different que propaga.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/propagator-propagate
"""
from __future__ import annotations

import clingo


class AllDifferent:
    """Ningún par de átomos `name(Item, Value)` verdaderos puede compartir `Value`.

    Contrato que los tests inspeccionan:
      self.state[thread_id]  dict {Value (Symbol): literal de solver que lo ocupa}
                             con los valores ocupados en ese hilo ahora mismo.
    Si `propagate_values` es False, solo detecta conflictos (tarea 1).
    Si es True, además deduce (tarea 2).
    """

    def __init__(self, name: str, propagate_values: bool = True) -> None:
        raise NotImplementedError("Tarea 1: implementa AllDifferent.__init__")

    def init(self, init: clingo.PropagateInit) -> None:
        raise NotImplementedError("Tarea 1: implementa AllDifferent.init")

    def propagate(self, control: clingo.PropagateControl, changes) -> None:
        raise NotImplementedError("Tarea 1: implementa AllDifferent.propagate")

    def undo(self, thread_id: int, assignment: clingo.Assignment, changes) -> None:
        raise NotImplementedError("Tarea 1: implementa AllDifferent.undo")


def solve_all_different(program: str, name: str, threads: int = 1) -> list[list[str]]:
    """Todos los answer sets (átomos visibles, ordenados) bajo la restricción all-different."""
    raise NotImplementedError("Tarea 3: implementa solve_all_different")


def conflicts(program: str, propagator) -> int:
    """Enumera todos los modelos con `propagator` y devuelve los conflictos que contó clasp."""
    raise NotImplementedError("Tarea 4: implementa conflicts")
