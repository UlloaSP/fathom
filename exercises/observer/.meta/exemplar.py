"""Solución de referencia de observer."""
from __future__ import annotations

from collections import Counter
from typing import Sequence

import clingo
from clingo import Function, Number, Observer, TruthValue


# -- Tarea 1 ----------------------------------------------------------------

class RuleCounter(Observer):
    def __init__(self) -> None:
        self.counts: Counter[str] = Counter()

    def rule(self, choice: bool, head: Sequence[int], body: Sequence[int]) -> None:
        if choice:
            kind = "choice"
        elif not head:
            kind = "constraint"
        elif len(head) > 1:
            kind = "disjunctive"
        elif not body:
            kind = "fact"
        else:
            kind = "normal"
        self.counts[kind] += 1

    def weight_rule(self, choice: bool, head: Sequence[int], lower_bound: int, body) -> None:
        self.counts["weight"] += 1

    def minimize(self, priority: int, literals) -> None:
        self.counts["minimize"] += 1

    def external(self, atom: int, value: TruthValue) -> None:
        self.counts["external"] += 1


KINDS = ("fact", "normal", "constraint", "disjunctive", "choice", "weight", "minimize", "external")


def count_rules(program: str) -> dict[str, int]:
    counter = RuleCounter()
    ctl = clingo.Control()
    ctl.register_observer(counter)
    ctl.add(program)
    ctl.ground()
    return {k: counter.counts[k] for k in KINDS}


# -- Tarea 2 ----------------------------------------------------------------

class OutputCollector(Observer):
    def __init__(self) -> None:
        self.names: dict[int, str] = {}
        self.facts: list[str] = []

    def output_atom(self, symbol: clingo.Symbol, atom: int) -> None:
        if atom == 0:
            self.facts.append(str(symbol))
        else:
            self.names[atom] = str(symbol)


def output_table(program: str) -> tuple[dict[int, str], list[str]]:
    collector = OutputCollector()
    ctl = clingo.Control()
    ctl.register_observer(collector)
    ctl.add(program)
    ctl.ground()
    return collector.names, sorted(collector.facts)


# -- Tarea 3 ----------------------------------------------------------------

class TextObserver(OutputCollector):
    def __init__(self) -> None:
        super().__init__()
        self.rules: list[tuple] = []

    def rule(self, choice, head, body):
        self.rules.append(("rule", choice, list(head), list(body)))

    def weight_rule(self, choice, head, lower_bound, body):
        self.rules.append(("weight", choice, list(head), lower_bound, list(body)))

    def minimize(self, priority, literals):
        self.rules.append(("minimize", priority, list(literals)))

    def external(self, atom, value):
        self.rules.append(("external", atom))


def ground_text(program: str) -> list[str]:
    obs = TextObserver()
    ctl = clingo.Control()
    ctl.register_observer(obs)
    ctl.add(program)
    ctl.ground()

    names = {sa.literal: str(sa.symbol) for sa in ctl.symbolic_atoms}
    names.update(obs.names)

    def atom(a: int) -> str:
        return names.get(a, f"#{a}")

    def lit(l: int) -> str:
        return atom(l) if l > 0 else "not " + atom(-l)

    def head_text(choice: bool, head: list[int]) -> str:
        heads = sorted(atom(a) for a in head)
        if choice:
            return "{" + "; ".join(heads) + "}"
        return " | ".join(heads)

    def finish(head: str, body: str) -> str:
        if not body:
            return f"{head}."
        return f"{head} :- {body}." if head else f":- {body}."

    lines = {f"{f}." for f in obs.facts}
    for r in obs.rules:
        if r[0] == "rule":
            _, choice, head, body = r
            lines.add(finish(head_text(choice, head), ", ".join(sorted(lit(l) for l in body))))
        elif r[0] == "weight":
            _, choice, head, lower, body = r
            elems = "; ".join(sorted(f"{lit(l)}={w}" for l, w in body))
            lines.add(finish(head_text(choice, head), f"{lower} {{ {elems} }}"))
        elif r[0] == "minimize":
            _, prio, lits = r
            elems = "; ".join(sorted(f"{w}@{prio}: {lit(l)}" for l, w in lits))
            lines.add(f"#minimize {{ {elems} }}.")
        else:
            lines.add(f"#external {atom(r[1])}.")
    return sorted(lines)


# -- Tarea 4 ----------------------------------------------------------------

class StepCounter(Observer):
    def __init__(self) -> None:
        self.current = 0
        self.per_step: list[int] = []

    def begin_step(self) -> None:
        self.current = 0

    def rule(self, choice, head, body) -> None:
        self.current += 1

    def weight_rule(self, choice, head, lower_bound, body) -> None:
        self.current += 1

    def end_step(self) -> None:
        self.per_step.append(self.current)


def rules_by_step(program: str, steps: int) -> list[int]:
    counter = StepCounter()
    ctl = clingo.Control()
    ctl.register_observer(counter)
    ctl.add(program)
    ctl.ground([("base", [])])
    ctl.solve()
    for k in range(1, steps + 1):
        ctl.ground([("step", [Number(k)])])
        ctl.solve()
    return counter.per_step
