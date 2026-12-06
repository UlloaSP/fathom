"""Solución de referencia de solve-result."""
from __future__ import annotations

import clingo


def _control(program: str, limit: int) -> clingo.Control:
    ctl = clingo.Control([f"--models={limit}"])
    ctl.add(program)
    ctl.ground()
    return ctl


def count_models(program: str, limit: int = 0) -> int:
    ctl = _control(program, limit)
    count = 0

    def on_model(_model: clingo.Model) -> None:
        nonlocal count
        count += 1

    ctl.solve(on_model=on_model)
    return count


def has_more_than(program: str, n: int) -> bool:
    # Con --models=n no basta: si hay exactamente n modelos, clasp se detiene
    # al llegar al límite sin comprobar si queda alguno más (exhausted=False).
    # Pidiendo n+1 la respuesta es directa.
    return count_models(program, n + 1) > n


def solve_status(program: str, limit: int = 0, interrupt: bool = False) -> dict:
    ctl = _control(program, limit)
    if interrupt:
        ctl.interrupt()  # la interrupción queda pendiente para el próximo solve
    count = 0

    def on_model(_model: clingo.Model) -> None:
        nonlocal count
        count += 1

    result = ctl.solve(on_model=on_model)
    return {
        "satisfiable": result.satisfiable,
        "exhausted": result.exhausted,
        "interrupted": result.interrupted,
        "models": count,
    }


def event_log(program: str, limit: int = 0) -> list[str]:
    ctl = _control(program, limit)
    events: list[str] = []
    ctl.solve(
        on_model=lambda m: events.append(f"model {m.number}"),
        on_finish=lambda r: events.append(f"finish {r}"),
        on_last=lambda m: events.append(f"last {m.number}"),
    )
    return events
