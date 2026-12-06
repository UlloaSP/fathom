"""Solución de referencia de statistics."""
from __future__ import annotations

from typing import Any

import clingo
from clingo.statistics import StatisticsMap

_RESULTS = {0: "UNKNOWN", 1: "SAT", 2: "UNSAT"}


def flatten(stats: Any, prefix: str = "") -> dict[str, float]:
    flat: dict[str, float] = {}
    if isinstance(stats, dict):
        items = stats.items()
    elif isinstance(stats, list):
        items = ((str(i), v) for i, v in enumerate(stats))
    else:
        return {prefix: stats}
    for key, value in items:
        path = f"{prefix}.{key}" if prefix else str(key)
        flat.update(flatten(value, path))
    return flat


def solve_report(program: str) -> dict[str, Any]:
    ctl = clingo.Control(["0"])
    ctl.add(program)
    ctl.ground()
    ctl.solve()
    stats = ctl.statistics  # se lee una vez: es una instantánea
    summary = stats["summary"]
    lp = stats["problem"]["lp"]
    solvers = stats["solving"]["solvers"]
    return {
        "result": _RESULTS[int(summary["result"])],
        "exhausted": bool(summary["exhausted"]),
        "models": int(summary["models"]["enumerated"]),
        "optimal": int(summary["models"]["optimal"]),
        "costs": [int(c) for c in summary["costs"]],
        "atoms": int(lp["atoms"]),
        "rules": int(lp["rules"]),
        "choices": int(solvers["choices"]),
        "conflicts": int(solvers["conflicts"]),
    }


def stats_at_level(program: str, level: int, threads: int = 1) -> dict:
    ctl = clingo.Control(["0", f"--parallel-mode={threads}"])
    ctl.configuration.stats = str(level)
    ctl.add(program)
    ctl.ground()
    ctl.solve()
    return ctl.statistics


def track_rounds(program: str, rounds: list[list[str]]) -> tuple[dict, dict]:
    ctl = clingo.Control(["0"])
    ctl.add(program)
    ctl.ground()
    for assumptions in rounds:
        lits = [(clingo.parse_term(a), True) for a in assumptions]
        found = 0

        def on_model(_model: clingo.Model) -> None:
            nonlocal found
            found += 1

        def on_statistics(step: StatisticsMap, accu: StatisticsMap) -> None:
            step["models"] = found
            accu["models"] = lambda old: (old or 0) + found
            accu["calls"] = lambda old: (old or 0) + 1
            if "per_call" in accu:
                accu["per_call"].append(found)
            else:
                accu["per_call"] = [found]

        ctl.solve(assumptions=lits, on_model=on_model, on_statistics=on_statistics)
    stats = ctl.statistics
    return stats["user_step"], stats["user_accu"]
