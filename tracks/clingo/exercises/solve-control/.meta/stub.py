"""solve-control: intervenir en la búsqueda desde on_model.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/solve-control
"""
from __future__ import annotations

from typing import Optional

import clingo


def project_by_hand(program: str, name: str, arity: int) -> list[list[str]]:
    """Proyecciones distintas de los answer sets sobre name/arity, con cláusulas de bloqueo.

    Cada proyección es una lista ordenada de cadenas; la lista exterior va ordenada.
    """
    raise NotImplementedError("Tarea 1: implementa project_by_hand")


def project_builtin(program: str, name: str, arity: int) -> list[list[str]]:
    """Lo mismo que project_by_hand, pero usando la proyección de clasp."""
    raise NotImplementedError("Tarea 2: implementa project_builtin")


def minimal_models(program: str, name: str, arity: int) -> list[list[str]]:
    """Proyecciones sobre name/arity que son mínimas respecto a la inclusión."""
    raise NotImplementedError("Tarea 3: implementa minimal_models")


def brave_by_hand(program: str) -> Optional[list[str]]:
    """Átomos verdaderos en algún answer set, sin usar --enum-mode. None si es UNSAT."""
    raise NotImplementedError("Tarea 4: implementa brave_by_hand")


def cautious_by_hand(program: str) -> Optional[list[str]]:
    """Átomos verdaderos en todos los answer sets, sin usar --enum-mode. None si es UNSAT."""
    raise NotImplementedError("Tarea 5: implementa cautious_by_hand")
