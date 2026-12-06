"""heuristic-decide: decide en qué rama busca clasp.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/heuristic-decide
"""
from __future__ import annotations

from typing import Sequence

import clingo

# ("p(1)", True) significa: «si p(1) está libre, prueba primero a hacerlo verdadero».
Preference = tuple[str, bool]


class PreferenceHeuristic:
    """Propagador cuyo único método útil es decide.

    Atributos que los tests consultan:
      decisions  veces que decide devolvió un literal propio
      fallbacks  veces que decide devolvió 0 y dejó decidir a clasp
    """

    def __init__(self, preferences: Sequence[Preference]) -> None:
        raise NotImplementedError("Tarea 1: implementa PreferenceHeuristic.__init__")

    def init(self, init: clingo.PropagateInit) -> None:
        raise NotImplementedError("Tarea 1: implementa PreferenceHeuristic.init")

    def decide(self, thread_id: int, assignment: clingo.Assignment, fallback: int) -> int:
        raise NotImplementedError("Tarea 1: implementa PreferenceHeuristic.decide")


def first_model(program: str, preferences: Sequence[Preference]) -> list[str] | None:
    """Primer modelo (átomos visibles, ordenados) guiado por PreferenceHeuristic, o None."""
    raise NotImplementedError("Tarea 2: implementa first_model")


def heuristic_directives(preferences: Sequence[Preference]) -> str:
    """Directivas #heuristic equivalentes a `preferences`."""
    raise NotImplementedError("Tarea 3: implementa heuristic_directives")


def first_model_domain(program: str, preferences: Sequence[Preference]) -> list[str] | None:
    """Como first_model, pero con --heuristic=Domain y las directivas de la tarea 3."""
    raise NotImplementedError("Tarea 4: implementa first_model_domain")
