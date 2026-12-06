"""theory-atoms: leer átomos de teoría desde Python.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/theory-atoms
"""
from __future__ import annotations

from typing import Any, Optional

import clingo
from clingo import TheoryTermType  # noqa: F401


def term_to_python(term: clingo.TheoryTerm) -> Any:
    """Número → int, símbolo → str, función → (nombre, *args), tupla → tuple,
    lista → list, conjunto → frozenset."""
    raise NotImplementedError("Tarea 1: implementa term_to_python")


def evaluate(term: clingo.TheoryTerm, env: Optional[dict[str, int]] = None) -> int:
    """Evalúa + - * binarios y - unario; el resto se busca en env por str(term)."""
    raise NotImplementedError("Tarea 2: implementa evaluate")


def read_constraints(program: str) -> list[dict]:
    """Lee cada átomo &sum tras el grounding como {"atom", "elements", "op", "bound"}."""
    raise NotImplementedError("Tarea 3: implementa read_constraints")


def check(program: str) -> list[tuple[list[str], list[str]]]:
    """Para cada modelo: (átomos visibles ordenados, átomos &sum violados ordenados)."""
    raise NotImplementedError("Tarea 4: implementa check")
