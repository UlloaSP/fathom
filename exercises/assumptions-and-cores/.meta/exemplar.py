"""Solución de referencia de assumptions-and-cores."""
from __future__ import annotations

from typing import Optional

import clingo


def _control(program: str, *args: str) -> clingo.Control:
    ctl = clingo.Control(list(args))
    ctl.add(program)
    ctl.ground()
    return ctl


def _parse(text: str) -> tuple[clingo.Symbol, bool]:
    """'p(1)' -> (p(1), True); 'not p(1)' -> (p(1), False)."""
    text = text.strip()
    if text.startswith("not "):
        return clingo.parse_term(text[4:]), False
    return clingo.parse_term(text), True


def check_with(program: str, true_atoms: list[str], false_atoms: list[str]) -> bool:
    ctl = _control(program)
    assumptions = []
    for text in true_atoms:
        symbol = clingo.parse_term(text)
        if ctl.symbolic_atoms[symbol] is None:
            # Un átomo inexistente no puede ser verdadero. Además, clingo lo
            # traduciría al literal -1, que puede ser el de otro átomo.
            return False
        assumptions.append((symbol, True))
    for text in false_atoms:
        symbol = clingo.parse_term(text)
        if ctl.symbolic_atoms[symbol] is not None:
            # Si no existe, ya es falso: no hay nada que suponer.
            assumptions.append((symbol, False))
    return ctl.solve(assumptions=assumptions).satisfiable


def _to_literal(ctl: clingo.Control, text: str) -> Optional[int]:
    """Literal de programa para 'a' o 'not a'. None = siempre cierto; 0 = imposible."""
    symbol, positive = _parse(text)
    atom = ctl.symbolic_atoms[symbol]
    if atom is None:
        return 0 if positive else None
    return atom.literal if positive else -atom.literal


def models_under(program: str, literals: list[str]) -> list[list[str]]:
    ctl = _control(program, "0")
    assumptions: list[int] = []
    for text in literals:
        lit = _to_literal(ctl, text)
        if lit == 0:
            return []
        if lit is not None:
            assumptions.append(lit)
    found: list[list[str]] = []
    ctl.solve(
        assumptions=assumptions,
        on_model=lambda m: found.append(sorted(str(s) for s in m.symbols(shown=True))),
    )
    return sorted(found)


def _literal_names(ctl: clingo.Control) -> dict[int, str]:
    names: dict[int, str] = {}
    for atom in ctl.symbolic_atoms:
        names[atom.literal] = str(atom.symbol)
        names[-atom.literal] = "not " + str(atom.symbol)
    return names


def explain(program: str, assumptions: list[str]) -> Optional[list[str]]:
    ctl = _control(program)
    lits = []
    for text in assumptions:
        symbol, positive = _parse(text)
        lits.append(ctl.symbolic_atoms[symbol].literal * (1 if positive else -1))
    cores: list[list[int]] = []
    result = ctl.solve(assumptions=lits, on_core=lambda core: cores.append(list(core)))
    if result.satisfiable:
        return None
    names = _literal_names(ctl)
    return sorted(names[lit] for lit in cores[0])


def minimal_explanation(program: str, assumptions: list[str]) -> Optional[list[str]]:
    ctl = _control(program)
    names = _literal_names(ctl)
    literal_of = {v: k for k, v in names.items()}

    def core_of(texts: list[str]) -> Optional[list[str]]:
        lits = [literal_of[t] for t in texts]
        cores: list[list[int]] = []
        result = ctl.solve(assumptions=lits, on_core=lambda c: cores.append(list(c)))
        if result.satisfiable:
            return None
        return sorted({names[l] for l in cores[0]})

    core = core_of([t.strip() for t in assumptions])
    if core is None:
        return None
    # Eliminación: probamos a quitar cada literal. Si sin él sigue siendo
    # insatisfacible, sobraba, y además aprovechamos el núcleo nuevo, que
    # puede haber descartado otros de golpe. Si sin él es satisfacible, es
    # imprescindible, y lo seguirá siendo en cualquier subconjunto.
    necessary: list[str] = []
    pending = core
    while pending:
        candidate, pending = pending[0], pending[1:]
        smaller = core_of(necessary + pending)
        if smaller is None:
            necessary.append(candidate)
        else:
            pending = [lit for lit in pending if lit in smaller]
    return sorted(necessary)


def answer_queries(program: str, queries: list[list[str]]) -> list[bool]:
    ctl = _control(program)
    results = []
    for query in queries:
        lits = []
        impossible = False
        for text in query:
            lit = _to_literal(ctl, text)
            if lit == 0:
                impossible = True
                break
            if lit is not None:
                lits.append(lit)
        results.append(False if impossible else ctl.solve(assumptions=lits).satisfiable)
    return results
