"""Solución de referencia de heuristic-decide."""
from __future__ import annotations

from typing import Sequence

import clingo

Preference = tuple[str, bool]


class PreferenceHeuristic:
    """Ramifica primero en los átomos de `preferences`, en ese orden y con ese signo."""

    def __init__(self, preferences: Sequence[Preference]) -> None:
        self.preferences = list(preferences)
        self.order: list[int] = []
        self.decisions = 0
        self.fallbacks = 0

    def init(self, init: clingo.PropagateInit) -> None:
        self.order = []
        for text, value in self.preferences:
            atom = init.symbolic_atoms[clingo.parse_term(text)]
            if atom is None:
                continue  # el átomo no llegó al programa ground
            lit = init.solver_literal(atom.literal)
            self.order.append(lit if value else -lit)

    def decide(self, thread_id: int, assignment: clingo.Assignment, fallback: int) -> int:
        for lit in self.order:
            if assignment.is_free(lit):
                self.decisions += 1
                return lit
        self.fallbacks += 1
        return 0


def _first_model(ctl: clingo.Control) -> list[str] | None:
    found: list[list[str]] = []
    ctl.solve(on_model=lambda m: found.append(sorted(str(s) for s in m.symbols(shown=True))))
    return found[0] if found else None


def first_model(program: str, preferences: Sequence[Preference]) -> list[str] | None:
    ctl = clingo.Control(["--models=1"])
    ctl.register_propagator(PreferenceHeuristic(preferences))
    ctl.add(program)
    ctl.ground()
    return _first_model(ctl)


def heuristic_directives(preferences: Sequence[Preference]) -> str:
    lines = []
    n = len(preferences)
    for i, (text, value) in enumerate(preferences):
        lines.append(f"#heuristic {text}. [{n - i},{'true' if value else 'false'}]")
    return "\n".join(lines)


def first_model_domain(program: str, preferences: Sequence[Preference]) -> list[str] | None:
    ctl = clingo.Control(["--models=1", "--heuristic=Domain"])
    ctl.add(program)
    ctl.add(heuristic_directives(preferences))
    ctl.ground()
    return _first_model(ctl)
