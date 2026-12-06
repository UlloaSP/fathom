"""solve-result: el veredicto del solver.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/solve-result
"""
from __future__ import annotations

import clingo


def count_models(program: str, limit: int = 0) -> int:
    """Cuenta los modelos que encuentra clingo con --models=limit (0 = todos)."""
    raise NotImplementedError("Tarea 1: implementa count_models")


def has_more_than(program: str, n: int) -> bool:
    """True si el programa tiene estrictamente más de n answer sets.

    No debe enumerar más modelos de los necesarios para responder.
    """
    raise NotImplementedError("Tarea 2: implementa has_more_than")


def solve_status(program: str, limit: int = 0, interrupt: bool = False) -> dict:
    """Resuelve y describe el resultado.

    Devuelve un diccionario con las claves:
      "satisfiable": True, False o None
      "exhausted":   bool
      "interrupted": bool
      "models":      número de modelos encontrados

    Si `interrupt` es True, pide la interrupción con Control.interrupt()
    justo antes de llamar a solve.
    """
    raise NotImplementedError("Tarea 3: implementa solve_status")


def event_log(program: str, limit: int = 0) -> list[str]:
    """Registra, en el orden en que ocurren, las llamadas a on_model,
    on_finish y on_last como "model N", "finish RESULTADO" y "last N"."""
    raise NotImplementedError("Tarea 4: implementa event_log")
