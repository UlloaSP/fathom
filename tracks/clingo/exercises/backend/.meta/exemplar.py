"""Solución de referencia de backend."""
from __future__ import annotations

from typing import Iterable

import clingo
from clingo import Function, Number


def _all_models(ctl: clingo.Control) -> list[list[str]]:
    found: list[list[str]] = []
    ctl.solve(on_model=lambda m: found.append(sorted(str(s) for s in m.symbols(shown=True))))
    return sorted(found)


def choose_subsets(names: list[str]) -> list[list[str]]:
    ctl = clingo.Control(["0"])
    with ctl.backend() as backend:
        atoms = [backend.add_atom(clingo.parse_term(n)) for n in names]
        backend.add_rule(atoms, choice=True)
    return _all_models(ctl)


def reachable(edges: Iterable[tuple[int, int]], start: int) -> list[int]:
    ctl = clingo.Control()
    with ctl.backend() as backend:
        def reach(n: int) -> int:
            return backend.add_atom(Function("reach", [Number(n)]))

        backend.add_rule([reach(start)])
        for u, v in edges:
            backend.add_rule([reach(v)], [reach(u)])
    result: list[int] = []
    ctl.solve(on_model=lambda m: result.extend(s.arguments[0].number for s in m.symbols(shown=True)))
    return sorted(result)


def at_least(names: list[str], k: int) -> list[list[str]]:
    ctl = clingo.Control(["0"])
    with ctl.backend() as backend:
        atoms = [backend.add_atom(clingo.parse_term(n)) for n in names]
        backend.add_rule(atoms, choice=True)
        enough = backend.add_atom()  # átomo auxiliar, sin símbolo: invisible
        backend.add_weight_rule([enough], k, [(a, 1) for a in atoms])
        backend.add_rule([], [-enough])  # :- not enough.
    return _all_models(ctl)


def cheapest(costs: dict[str, int], k: int) -> tuple[list[str], int]:
    ctl = clingo.Control()
    with ctl.backend() as backend:
        atoms = {name: backend.add_atom(clingo.parse_term(name)) for name in costs}
        backend.add_rule(list(atoms.values()), choice=True)
        enough = backend.add_atom()
        backend.add_weight_rule([enough], k, [(a, 1) for a in atoms.values()])
        backend.add_rule([], [-enough])
        backend.add_minimize(0, [(atoms[n], c) for n, c in costs.items()])
    best: tuple[list[str], int] = ([], 0)

    def on_model(model: clingo.Model) -> None:
        nonlocal best
        best = (sorted(str(s) for s in model.symbols(shown=True)), model.cost[0])

    result = ctl.solve(on_model=on_model)
    if not result.satisfiable:
        raise ValueError("no hay ninguna selección posible")
    return best


def forbid(program: str, atoms: list[str]) -> list[list[str]]:
    ctl = clingo.Control(["0"])
    ctl.add(program)
    ctl.ground()
    with ctl.backend() as backend:
        for text in atoms:
            atom = ctl.symbolic_atoms[clingo.parse_term(text)]
            if atom is not None:
                backend.add_rule([], [atom.literal])
    return _all_models(ctl)
