"""model-anatomy: qué hay dentro de un clingo.Model.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/model-anatomy
"""
from __future__ import annotations

from typing import Optional

import clingo


def anatomy(program: str) -> list[dict[str, list[str]]]:
    """Para cada answer set, un dict con las claves atoms, terms, shown y false.

    Cada valor es una lista ordenada de cadenas. La lista de dicts va ordenada
    por la clave "atoms".
    """
    raise NotImplementedError("Tarea 1: implementa anatomy")


def count_models_with(program: str, atom: str) -> int:
    """Cuántos answer sets contienen el átomo `atom` (dado como texto, p. ej. "q(1)")."""
    raise NotImplementedError("Tarea 2: implementa count_models_with")


def truth_table(program: str, literals: list[str]) -> list[tuple[bool, ...]]:
    """Para cada answer set, una tupla con el valor de verdad de cada literal.

    Un literal es un átomo ("a", "p(1)") o su negación ("not a"). La lista de
    tuplas va ordenada.
    """
    raise NotImplementedError("Tarea 3: implementa truth_table")


def consequences(program: str, kind: str) -> Optional[list[str]]:
    """Consecuencias valientes ("brave") o prudentes ("cautious") visibles.

    Devuelve una lista ordenada de cadenas, o None si el programa no tiene
    answer sets. Cualquier otro `kind` lanza ValueError.
    """
    raise NotImplementedError("Tarea 4: implementa consequences")


def model_metadata(program: str, threads: int = 1) -> list[dict]:
    """Metadatos de cada modelo: number, thread_id y type (nombre del ModelType).

    Resuelve con `threads` hilos. Lista ordenada por "number".
    """
    raise NotImplementedError("Tarea 5: implementa model_metadata")
