"""Solución de referencia de difference-logic."""
from __future__ import annotations

from typing import Hashable, Optional, Sequence

import clingo
from clingo import TheoryTermType

THEORY = """
#theory dl {
    constant { - : 1, unary };
    diff_term { - : 1, binary, left };
    &diff/0 : diff_term, {<=}, constant, any
}.
"""

Edge = tuple[str, str, int, Hashable]


def _number(term: clingo.TheoryTerm) -> int:
    if term.type == TheoryTermType.Number:
        return term.number
    if term.type == TheoryTermType.Function and term.name == "-" and len(term.arguments) == 1:
        return -_number(term.arguments[0])
    raise ValueError(f"se esperaba un entero y llegó {term}")


def parse_diff(atom: clingo.TheoryAtom) -> tuple[str, str, int]:
    if len(atom.elements) != 1 or len(atom.elements[0].terms) != 1:
        raise ValueError(f"&diff necesita exactamente un elemento: {atom}")
    term = atom.elements[0].terms[0]
    if term.type != TheoryTermType.Function or term.name != "-" or len(term.arguments) != 2:
        raise ValueError(f"se esperaba x - y y llegó {term}")
    op, bound = atom.guard
    if op != "<=":
        raise ValueError(f"operador no soportado: {op}")
    x, y = term.arguments
    return str(x), str(y), _number(bound)


def negative_cycle(edges: Sequence[Edge]) -> tuple[Optional[list[Hashable]], dict[str, int]]:
    """Bellman-Ford desde una fuente virtual conectada a todos los nodos con peso 0.

    Una arista (u, v, w, tag) significa d(v) <= d(u) + w.
    """
    nodes = {u for u, _, _, _ in edges} | {v for _, v, _, _ in edges}
    dist = {n: 0 for n in nodes}
    pred: dict[str, tuple[str, Hashable]] = {}
    changed: Optional[str] = None
    for _ in range(len(nodes) + 1):
        changed = None
        for u, v, w, tag in edges:
            if dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                pred[v] = (u, tag)
                changed = v
        if changed is None:
            return None, dist
    # Tras |V| rondas con cambios hay un ciclo negativo. Retrocedemos |V| pasos
    # para caer seguro dentro de él y luego lo recorremos una vez.
    node = changed
    for _ in range(len(nodes)):
        node = pred[node][0]
    cycle: list[Hashable] = []
    current = node
    while True:
        parent, tag = pred[current]
        cycle.append(tag)
        current = parent
        if current == node:
            break
    return cycle, dist


class DifferenceLogic:
    def __init__(self) -> None:
        self.edges: list[Edge] = []
        self.values: list[Optional[dict[str, int]]] = []

    def init(self, init: clingo.PropagateInit) -> None:
        self.edges = []
        for atom in init.theory_atoms:
            if atom.term.name != "diff":
                continue
            x, y, c = parse_diff(atom)
            lit = init.solver_literal(atom.literal)
            init.add_watch(lit)
            # x - y <= c  ⇔  d(x) <= d(y) + c  ⇔  arista y → x con peso c
            self.edges.append((y, x, c, lit))
        self.values = [None] * init.number_of_threads

    def check(self, control: clingo.PropagateControl) -> None:
        assignment = control.assignment
        active = [e for e in self.edges if assignment.is_true(e[3])]
        cycle, dist = negative_cycle(active)
        if cycle is not None:
            control.add_clause([-lit for lit in set(cycle)])
            return
        variables = {n for e in self.edges for n in (e[0], e[1])}
        values = {v: dist.get(v, 0) for v in variables}
        low = min(values.values(), default=0)
        self.values[control.thread_id] = {v: d - low for v, d in values.items()}


def solve_dl(program: str, threads: int = 1) -> list[tuple[list[str], dict[str, int]]]:
    args = ["0"] + ([f"--parallel-mode={threads}"] if threads > 1 else [])
    ctl = clingo.Control(args)
    prop = DifferenceLogic()
    ctl.register_propagator(prop)
    ctl.add(THEORY)
    ctl.add(program)
    ctl.ground()
    out: list[tuple[list[str], dict[str, int]]] = []

    def on_model(model: clingo.Model) -> None:
        atoms = sorted(str(s) for s in model.symbols(shown=True))
        out.append((atoms, dict(prop.values[model.thread_id])))

    ctl.solve(on_model=on_model)
    return sorted(out, key=lambda pair: pair[0])
