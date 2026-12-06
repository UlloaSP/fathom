"""hello-control: tu primer Control.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/hello-control
"""
from __future__ import annotations

from typing import Iterable, Optional

import clingo


def answer_sets(program: str) -> list[list[str]]:
    """Devuelve todos los answer sets de `program`.

    Cada answer set es la lista ordenada de los átomos visibles (los que
    respetan #show) como cadenas. La lista exterior también va ordenada.
    """
    raise NotImplementedError("Tarea 1: implementa answer_sets")


def first_answer_set(program: str) -> Optional[list[str]]:
    """Devuelve un único answer set (lista ordenada de cadenas) o None si no hay."""
    raise NotImplementedError("Tarea 2: implementa first_answer_set")


def answer_sets_from_files(paths: Iterable[str]) -> list[list[str]]:
    """Como answer_sets, pero el programa está repartido en ficheros."""
    raise NotImplementedError("Tarea 3: implementa answer_sets_from_files")


def all_atoms(program: str) -> list[list[str]]:
    """Como answer_sets, pero incluye también los átomos ocultos por #show."""
    raise NotImplementedError("Tarea 4: implementa all_atoms")
