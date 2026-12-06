"""Solución de referencia de ast-building."""
from __future__ import annotations

from typing import Iterable, Optional, Union

import clingo
from clingo import ast
from clingo.ast import AST, ComparisonOperator, Location, Position, Sign, Transformer

Value = Union[int, str, clingo.Symbol]

_POS = Position("<generated>", 1, 1)
LOC = Location(_POS, _POS)

_SIGNS = {"": Sign.NoSign, "not": Sign.Negation, "not not": Sign.DoubleNegation}


def term(value: Value) -> AST:
    # bool es subclase de int: hay que descartarlo antes de comprobar int.
    if isinstance(value, bool):
        raise TypeError("los booleanos no son términos de ASP")
    if isinstance(value, int):
        return ast.SymbolicTerm(LOC, clingo.Number(value))
    if isinstance(value, clingo.Symbol):
        return ast.SymbolicTerm(LOC, value)
    if isinstance(value, str) and value:
        if value[0].isupper() or value[0] == "_":
            return ast.Variable(LOC, value)
        return ast.SymbolicTerm(LOC, clingo.Function(value))
    raise TypeError(f"no sé convertir {value!r} en término")


def literal(name: str, args: Iterable[Value] = (), sign: str = "") -> AST:
    if sign not in _SIGNS:
        raise ValueError(f"signo desconocido: {sign!r}")
    function = ast.Function(LOC, name, [term(a) for a in args], 0)
    return ast.Literal(LOC, _SIGNS[sign], ast.SymbolicAtom(function))


def rule(head: Optional[AST], body: Iterable[AST] = ()) -> AST:
    if head is None:
        head = ast.Literal(LOC, Sign.NoSign, ast.BooleanConstant(False))
    return ast.Rule(LOC, head, list(body))


def choice(name: str, options: Iterable[Value], lower: Optional[int] = None,
           upper: Optional[int] = None, body: Iterable[AST] = ()) -> AST:
    elements = [ast.ConditionalLiteral(LOC, literal(name, [o]), []) for o in options]
    left = None if lower is None else ast.Guard(ComparisonOperator.LessEqual, term(lower))
    right = None if upper is None else ast.Guard(ComparisonOperator.LessEqual, term(upper))
    return ast.Rule(LOC, ast.Aggregate(LOC, left, elements, right), list(body))


class _Relocate(Transformer):
    def __init__(self, location: Location) -> None:
        self.location = location

    def visit(self, node: AST, *args, **kwargs) -> AST:
        node = super().visit(node, *args, **kwargs)
        if "location" in node.keys():
            node = node.update(location=self.location)
        return node


def relocate(node: AST, filename: str, line: int) -> AST:
    pos = Position(filename, line, 1)
    return _Relocate(Location(pos, pos))(node)


def solve_statements(statements: Iterable[AST]) -> tuple[Optional[list[list[str]]], list[str]]:
    messages: list[str] = []
    ctl = clingo.Control(["0"], logger=lambda code, msg: messages.append(msg))
    try:
        with ast.ProgramBuilder(ctl) as builder:
            for stm in statements:
                builder.add(stm)
        ctl.ground()
    except RuntimeError:
        return None, messages
    models: list[list[str]] = []
    ctl.solve(on_model=lambda m: models.append(sorted(str(s) for s in m.symbols(shown=True))))
    return sorted(models), messages
