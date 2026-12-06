"""ast-transformer: reescribir programas antes del grounding.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/ast-transformer
"""
from __future__ import annotations

from typing import Callable, Optional

import clingo  # noqa: F401
from clingo import ast  # noqa: F401
from clingo.ast import AST, Transformer  # noqa: F401


def rename_predicate(program: str, old: str, new: str) -> list[str]:
    """Renombra el predicado `old` a `new` (cualquier aridad) en átomos y #show p/n.

    Devuelve cada sentencia transformada como cadena, en orden.
    """
    raise NotImplementedError("Tarea 1: implementa rename_predicate")


def add_argument(program: str, signature: str, term: str) -> list[str]:
    """Añade `term` como último argumento de cada átomo con firma `signature` ("at/2")."""
    raise NotImplementedError("Tarea 2: implementa add_argument")


def add_body_literal(program: str, literal: str) -> list[str]:
    """Añade el literal `literal` (texto ASP) al final del cuerpo de cada regla."""
    raise NotImplementedError("Tarea 3: implementa add_body_literal")


def relax(program: str) -> list[str]:
    """Elimina las restricciones y los literales con `not` o `not not` de los cuerpos."""
    raise NotImplementedError("Tarea 4: implementa relax")


def answer_sets_after(program: str, transform: Callable[[AST], Optional[AST]]) -> list[list[str]]:
    """Aplica `transform` a cada sentencia, añade el resultado con ProgramBuilder y resuelve.

    Si `transform` devuelve None, la sentencia se descarta. Devuelve todos los
    answer sets (símbolos visibles como cadenas, ordenados en los dos niveles).
    """
    raise NotImplementedError("Tarea 5: implementa answer_sets_after")
