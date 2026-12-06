"""statistics: lo que clingo mide y lo que mides tú.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/statistics
"""
from __future__ import annotations

from typing import Any

import clingo


def flatten(stats: Any, prefix: str = "") -> dict[str, float]:
    """Aplana un árbol de estadísticas (dicts y listas anidados).

    Las claves resultantes son rutas con puntos; los elementos de una lista
    usan su índice: {"a": {"b": [1.0, 2.0]}} -> {"a.b.0": 1.0, "a.b.1": 2.0}.
    """
    raise NotImplementedError("Tarea 1: implementa flatten")


def solve_report(program: str) -> dict[str, Any]:
    """Resuelve `program` pidiendo todos los modelos y resume sus estadísticas.

    Claves: result ("SAT" | "UNSAT" | "UNKNOWN"), exhausted (bool),
    models, optimal, atoms, rules, choices, conflicts (int) y costs (list[int]).
    """
    raise NotImplementedError("Tarea 2: implementa solve_report")


def stats_at_level(program: str, level: int, threads: int = 1) -> dict:
    """Resuelve `program` (todos los modelos, `threads` hilos) con el nivel de
    estadísticas `level`, fijado a través de la configuración, y devuelve
    ctl.statistics."""
    raise NotImplementedError("Tarea 3: implementa stats_at_level")


def track_rounds(program: str, rounds: list[list[str]]) -> tuple[dict, dict]:
    """Resuelve `program` una vez por ronda, sobre el mismo Control, con las
    suposiciones de esa ronda (átomos que deben ser verdaderos), y publica
    estadísticas de usuario.

    Devuelve (user_step, user_accu) tal como quedan tras la última ronda.
    """
    raise NotImplementedError("Tarea 4: implementa track_rounds")
