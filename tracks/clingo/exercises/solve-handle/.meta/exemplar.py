"""Solución de referencia de solve-handle."""
from __future__ import annotations

import threading
from typing import Callable, Iterator, Optional

import clingo


def _strs(model: clingo.Model) -> list[str]:
    return sorted(str(s) for s in model.symbols(shown=True))


def _control(program: str) -> clingo.Control:
    ctl = clingo.Control(["0"])
    ctl.add(program)
    ctl.ground()
    return ctl


def first_n_models(program: str, n: int) -> list[list[str]]:
    if n <= 0:
        return []
    ctl = _control(program)
    models: list[list[str]] = []
    with ctl.solve(yield_=True) as handle:
        for model in handle:
            models.append(_strs(model))
            if len(models) == n:
                break
    return models


def find_first(
    program: str, predicate: Callable[[list[str]], bool]
) -> tuple[Optional[list[str]], bool]:
    ctl = _control(program)
    found: list[list[str]] = []

    def on_model(model: clingo.Model) -> bool:
        atoms = _strs(model)
        if predicate(atoms):
            found.append(atoms)
            return False  # detiene la búsqueda
        return True

    result = ctl.solve(on_model=on_model)
    return (found[0] if found else None), result.exhausted


def solve_with_timeout(program: str, seconds: float) -> str:
    ctl = clingo.Control()
    ctl.add(program)
    ctl.ground()
    with ctl.solve(async_=True) as handle:
        if not handle.wait(seconds):
            handle.cancel()
        result = handle.get()
    if result.satisfiable:
        return "SAT"
    if result.unsatisfiable:
        return "UNSAT"
    return "UNKNOWN"


def iter_models(program: str) -> Iterator[list[str]]:
    ctl = _control(program)
    with ctl.solve(yield_=True) as handle:
        for model in handle:
            # Convertimos antes de ceder el control: el Model caduca en la
            # siguiente iteración.
            yield _strs(model)


def interrupt_after(program: str, seconds: float) -> dict:
    ctl = clingo.Control()
    ctl.add(program)
    ctl.ground()
    timer = threading.Timer(seconds, ctl.interrupt)
    timer.start()
    try:
        result = ctl.solve()
    finally:
        timer.cancel()
    if result.satisfiable:
        name = "SAT"
    elif result.unsatisfiable:
        name = "UNSAT"
    else:
        name = "UNKNOWN"
    return {"result": name, "interrupted": result.interrupted}
