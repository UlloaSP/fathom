"""Solución de referencia de propagator-check."""
from __future__ import annotations

from collections import Counter
from typing import Optional

import clingo
from clingo import PropagatorCheckMode


class _Recorder:
    """Propagador que solo mira: guarda el literal de solver de cada átomo."""

    def __init__(self, name: str, arity: int) -> None:
        self.name = name
        self.arity = arity
        self.mapping: dict[str, int] = {}

    def init(self, init: clingo.PropagateInit) -> None:
        for atom in init.symbolic_atoms.by_signature(self.name, self.arity):
            self.mapping[str(atom.symbol)] = init.solver_literal(atom.literal)


def solver_literals(program: str, name: str, arity: int) -> dict[str, int]:
    recorder = _Recorder(name, arity)
    ctl = clingo.Control()
    ctl.register_propagator(recorder)
    ctl.add(program)
    ctl.ground()
    ctl.solve()
    return recorder.mapping


class AtMostK:
    """Rechaza toda asignación con más de `k` átomos `name/arity` verdaderos."""

    def __init__(self, name: str, arity: int, k: int, mode: Optional[PropagatorCheckMode] = None) -> None:
        self.name = name
        self.arity = arity
        self.k = k
        self.mode = mode
        # literal de solver -> cuántos átomos de la firma comparten ese literal
        self.weight: Counter[int] = Counter()
        self.total_checks = 0
        self.partial_checks = 0

    def init(self, init: clingo.PropagateInit) -> None:
        if self.mode is not None:
            init.check_mode = self.mode
        self.weight = Counter()
        for atom in init.symbolic_atoms.by_signature(self.name, self.arity):
            lit = init.solver_literal(atom.literal)
            self.weight[lit] += 1
            # Vamos a escribir cláusulas sobre este literal sin vigilarlo.
            init.freeze_literal(lit)

    def check(self, control: clingo.PropagateControl) -> None:
        assignment = control.assignment
        if assignment.is_total:
            self.total_checks += 1
        else:
            self.partial_checks += 1
        true_lits: list[int] = []
        count = 0
        for lit, weight in self.weight.items():
            if assignment.is_true(lit):
                true_lits.append(lit)
                count += weight
                if count > self.k:
                    # Estos literales, juntos, ya sobran: prohibimos la combinación.
                    if not control.add_clause([-l for l in true_lits]):
                        return
                    return


def solve_at_most(program: str, name: str, arity: int, k: int, threads: int = 1) -> list[list[str]]:
    args = ["0"]
    if threads > 1:
        args.append(f"--parallel-mode={threads}")
    ctl = clingo.Control(args)
    ctl.register_propagator(AtMostK(name, arity, k))
    ctl.add(program)
    ctl.ground()
    models: list[list[str]] = []
    ctl.solve(on_model=lambda m: models.append(sorted(str(s) for s in m.symbols(shown=True))))
    return sorted(models)
