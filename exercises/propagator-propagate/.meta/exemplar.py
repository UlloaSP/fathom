"""Solución de referencia de propagator-propagate."""
from __future__ import annotations

import clingo


class AllDifferent:
    """Ningún par de átomos `name(Item, Value)` verdaderos puede compartir `Value`."""

    def __init__(self, name: str, propagate_values: bool = True) -> None:
        self.name = name
        self.propagate_values = propagate_values
        self.values_of: dict[int, set[clingo.Symbol]] = {}
        self.literals_of: dict[clingo.Symbol, list[int]] = {}
        self.state: list[dict[clingo.Symbol, int]] = []

    def init(self, init: clingo.PropagateInit) -> None:
        self.values_of = {}
        self.literals_of = {}
        for atom in init.symbolic_atoms.by_signature(self.name, 2):
            lit = init.solver_literal(atom.literal)
            value = atom.symbol.arguments[1]
            self.values_of.setdefault(lit, set()).add(value)
            lits = self.literals_of.setdefault(value, [])
            if lit in lits:
                # Dos átomos con el mismo valor comparten literal: ese literal,
                # por sí solo, ya pone dos ítems en el mismo valor.
                if not init.add_clause([-lit]):
                    return
            else:
                lits.append(lit)
        for lit in self.values_of:
            init.add_watch(lit)
        self.state = [{} for _ in range(init.number_of_threads)]

    def propagate(self, control: clingo.PropagateControl, changes) -> None:
        state = self.state[control.thread_id]
        assignment = control.assignment
        for lit in changes:
            for value in self.values_of[lit]:
                owner = state.get(value)
                if owner is not None and owner != lit:
                    # Conflicto: dos literales verdaderos para el mismo valor.
                    if not control.add_nogood([owner, lit]) or not control.propagate():
                        return
                    continue
                state[value] = lit
                if not self.propagate_values:
                    continue
                for other in self.literals_of[value]:
                    if other != lit and not assignment.is_false(other):
                        if not control.add_clause([-lit, -other]) or not control.propagate():
                            return

    def undo(self, thread_id: int, assignment: clingo.Assignment, changes) -> None:
        state = self.state[thread_id]
        for lit in changes:
            for value in self.values_of[lit]:
                if state.get(value) == lit:
                    del state[value]


def solve_all_different(program: str, name: str, threads: int = 1) -> list[list[str]]:
    args = ["0"]
    if threads > 1:
        args.append(f"--parallel-mode={threads}")
    ctl = clingo.Control(args)
    ctl.register_propagator(AllDifferent(name))
    ctl.add(program)
    ctl.ground()
    models: list[list[str]] = []
    ctl.solve(on_model=lambda m: models.append(sorted(str(s) for s in m.symbols(shown=True))))
    return sorted(models)


def conflicts(program: str, propagator) -> int:
    ctl = clingo.Control(["0"])
    ctl.register_propagator(propagator)
    ctl.add(program)
    ctl.ground()
    ctl.solve()
    return int(ctl.statistics["solving"]["solvers"]["conflicts"])
