"""ast-building: construir programas nodo a nodo.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/ast-building
"""
from __future__ import annotations

from typing import Iterable, Optional, Union

import clingo
from clingo import ast  # noqa: F401
from clingo.ast import AST, Location, Position

Value = Union[int, str, clingo.Symbol]

_POS = Position("<generated>", 1, 1)
LOC = Location(_POS, _POS)


def term(value: Value) -> AST:
    """int → número, str en mayúscula o "_" → variable, otro str → constante, Symbol → tal cual."""
    raise NotImplementedError("Tarea 1: implementa term")


def literal(name: str, args: Iterable[Value] = (), sign: str = "") -> AST:
    """Literal con átomo name(args...). `sign` es "", "not" o "not not"."""
    raise NotImplementedError("Tarea 2: implementa literal")


def rule(head: Optional[AST], body: Iterable[AST] = ()) -> AST:
    """Regla head :- body. Con head=None, una restricción."""
    raise NotImplementedError("Tarea 2: implementa rule")


def choice(name: str, options: Iterable[Value], lower: Optional[int] = None,
           upper: Optional[int] = None, body: Iterable[AST] = ()) -> AST:
    """Regla lower <= { name(o1); name(o2); ... } <= upper :- body."""
    raise NotImplementedError("Tarea 3: implementa choice")


def relocate(node: AST, filename: str, line: int) -> AST:
    """Copia de `node` en la que todas las ubicaciones apuntan a filename:line:1."""
    raise NotImplementedError("Tarea 4: implementa relocate")


def solve_statements(statements: Iterable[AST]) -> tuple[Optional[list[list[str]]], list[str]]:
    """Añade las sentencias a un Control, resuelve y devuelve (answer sets, mensajes).

    Si el grounding falla, devuelve (None, mensajes).
    """
    raise NotImplementedError("Tarea 5: implementa solve_statements")
