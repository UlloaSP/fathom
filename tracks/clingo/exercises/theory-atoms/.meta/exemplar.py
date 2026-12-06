"""Solución de referencia de theory-atoms."""
from __future__ import annotations

import operator
from typing import Any, Optional

import clingo
from clingo import TheoryTermType

_BINARY = {"+": operator.add, "-": operator.sub, "*": operator.mul}
_COMPARE = {
    "<=": operator.le, ">=": operator.ge, "=": operator.eq,
    "<": operator.lt, ">": operator.gt, "!=": operator.ne,
}


def term_to_python(term: clingo.TheoryTerm) -> Any:
    kind = term.type
    if kind == TheoryTermType.Number:
        return term.number
    if kind == TheoryTermType.Symbol:
        return term.name
    args = [term_to_python(a) for a in term.arguments]
    if kind == TheoryTermType.Function:
        return (term.name, *args)
    if kind == TheoryTermType.Tuple:
        return tuple(args)
    if kind == TheoryTermType.List:
        return args
    if kind == TheoryTermType.Set:
        return frozenset(args)
    raise ValueError(f"tipo de término desconocido: {kind}")


def evaluate(term: clingo.TheoryTerm, env: Optional[dict[str, int]] = None) -> int:
    env = env or {}
    kind = term.type
    if kind == TheoryTermType.Number:
        return term.number
    if kind == TheoryTermType.Function:
        args = term.arguments
        if term.name == "-" and len(args) == 1:
            return -evaluate(args[0], env)
        if term.name in _BINARY and len(args) == 2:
            return _BINARY[term.name](evaluate(args[0], env), evaluate(args[1], env))
    if kind in (TheoryTermType.Function, TheoryTermType.Symbol):
        return env[str(term)]  # KeyError si falta
    raise ValueError(f"no sé evaluar {term}")


def _atom_names(ctl: clingo.Control) -> dict[int, str]:
    names: dict[int, str] = {}
    for sa in ctl.symbolic_atoms:
        names.setdefault(sa.literal, str(sa.symbol))
    return names


def _condition_text(literals, names: dict[int, str]) -> tuple[str, ...]:
    out = []
    for lit in literals:
        name = names[abs(lit)]
        out.append(name if lit > 0 else f"not {name}")
    return tuple(sorted(out))


def _grounded(program: str) -> clingo.Control:
    ctl = clingo.Control(["0"])
    ctl.add(program)
    ctl.ground()
    return ctl


def read_constraints(program: str) -> list[dict]:
    ctl = _grounded(program)
    names = _atom_names(ctl)
    result = []
    for atom in ctl.theory_atoms:
        if atom.term.name != "sum" or atom.guard is None:
            continue
        op, bound = atom.guard
        elements = sorted(
            (",".join(str(t) for t in el.terms), _condition_text(el.condition, names))
            for el in atom.elements
        )
        result.append({"atom": str(atom), "elements": elements, "op": op, "bound": evaluate(bound)})
    return sorted(result, key=lambda c: c["atom"])


def check(program: str) -> list[tuple[list[str], list[str]]]:
    ctl = _grounded(program)
    # Los átomos de teoría dejan de existir al llamar a solve: copiamos ya
    # todo lo necesario a estructuras de Python.
    constraints = []
    for atom in ctl.theory_atoms:
        if atom.term.name != "sum" or atom.guard is None:
            continue
        op, bound = atom.guard
        elements = [(evaluate(el.terms[0]), list(el.condition)) for el in atom.elements]
        constraints.append((str(atom), atom.literal, elements, _COMPARE[op], evaluate(bound)))

    results: list[tuple[list[str], list[str]]] = []

    def holds(model: clingo.Model, literal: int) -> bool:
        return model.is_true(literal) if literal > 0 else not model.is_true(-literal)

    def on_model(model: clingo.Model) -> None:
        violated = []
        for text, literal, elements, compare, bound in constraints:
            if literal and not model.is_true(literal):
                continue
            total = sum(value for value, cond in elements if all(holds(model, l) for l in cond))
            if not compare(total, bound):
                violated.append(text)
        shown = sorted(str(s) for s in model.symbols(shown=True))
        results.append((shown, sorted(violated)))

    ctl.solve(on_model=on_model)
    return sorted(results)
