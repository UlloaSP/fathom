"""Solución de referencia de optimization."""
from __future__ import annotations

from typing import Optional

import clingo


def _strs(model: clingo.Model) -> list[str]:
    return sorted(str(s) for s in model.symbols(shown=True))


def _control(program: str, *args: str) -> clingo.Control:
    ctl = clingo.Control(["0", *args])
    ctl.add(program)
    ctl.ground()
    return ctl


def optimum(program: str) -> Optional[dict]:
    ctl = _control(program)
    best: list[dict] = []

    def on_model(model: clingo.Model) -> None:
        # En modo opt cada modelo mejora al anterior: basta con quedarse el último.
        best[:] = [{"cost": list(model.cost), "atoms": _strs(model)}]

    result = ctl.solve(on_model=on_model)
    if not best:
        return None
    best[0]["proven"] = result.exhausted
    return best[0]


def all_optimal(program: str) -> list[list[str]]:
    ctl = _control(program, "--opt-mode=optN")
    found: list[list[str]] = []

    def on_model(model: clingo.Model) -> None:
        if model.optimality_proven:
            found.append(_strs(model))

    ctl.solve(on_model=on_model)
    return sorted(found)


def cost_trace(program: str) -> list[list[int]]:
    ctl = _control(program)
    trace: list[list[int]] = []
    ctl.solve(on_model=lambda m: trace.append(list(m.cost)))
    return trace


def models_within(program: str, bound: list[int]) -> list[list[str]]:
    mode = "--opt-mode=enum," + ",".join(str(b) for b in bound)
    ctl = _control(program, mode)
    found: list[list[str]] = []
    ctl.solve(on_model=lambda m: found.append(_strs(m)))
    return sorted(found)


def knapsack(items: dict[str, tuple[int, int]], capacity: int) -> tuple[int, list[str]]:
    facts = "".join(
        f"item({clingo.String(name)},{weight},{value}).\n"
        for name, (weight, value) in items.items()
    )
    program = facts + f"""
    {{ take(N) : item(N,_,_) }}.
    :- #sum {{ W,N : take(N), item(N,W,_) }} > {capacity}.
    % N en la tupla: dos objetos con el mismo valor deben sumar los dos.
    #maximize {{ V,N : take(N), item(N,_,V) }}.
    #show take/1.
    """
    ctl = _control(program)
    best: list[tuple[int, list[str]]] = []

    def on_model(model: clingo.Model) -> None:
        names = sorted(s.arguments[0].string for s in model.symbols(shown=True))
        best[:] = [(-model.cost[0] if model.cost else 0, names)]

    ctl.solve(on_model=on_model)
    return best[0]
