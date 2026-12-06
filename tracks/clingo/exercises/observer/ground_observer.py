"""observer: espiar el programa ground.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/observer
"""
from __future__ import annotations

import clingo
from clingo import Observer


def count_rules(program: str) -> dict[str, int]:
    """Cuenta las sentencias ground que el grounder produce para `program`.

    Claves (todas presentes, aunque valgan 0): fact, normal, constraint,
    disjunctive, choice, weight, minimize, external.
    """
    raise NotImplementedError("Tarea 1: implementa count_rules")


def output_table(program: str) -> tuple[dict[int, str], list[str]]:
    """Devuelve (átomo -> símbolo visible, hechos visibles ordenados)."""
    raise NotImplementedError("Tarea 2: implementa output_table")


def ground_text(program: str) -> list[str]:
    """Reconstruye el programa ground como texto: una línea por sentencia,
    sin repeticiones y en orden alfabético. El formato exacto está en
    instructions.md."""
    raise NotImplementedError("Tarea 3: implementa ground_text")


def rules_by_step(program: str, steps: int) -> list[int]:
    """Número de reglas (normales y de peso) que recibe el solver en cada paso.

    Paso 0: la parte base. Pasos 1..steps: la parte step(k) con k = 1..steps.
    Cada grounding va seguido de un solve.
    """
    raise NotImplementedError("Tarea 4: implementa rules_by_step")
