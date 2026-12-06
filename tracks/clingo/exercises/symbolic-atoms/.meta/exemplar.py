"""Solución de referencia de symbolic-atoms."""
from __future__ import annotations

from typing import Iterable, Optional

import clingo


def _grounded(program: str) -> clingo.Control:
    ctl = clingo.Control(["0"])
    ctl.add(program)
    ctl.ground()
    return ctl


def _kind(atom: clingo.SymbolicAtom) -> str:
    if atom.is_fact:
        return "fact"
    if atom.is_external:
        return "external"
    return "rule"


def atom_table(program: str) -> list[tuple[str, str]]:
    ctl = _grounded(program)
    return sorted((str(atom.symbol), _kind(atom)) for atom in ctl.symbolic_atoms)


def _signature_name(name: str, arity: int, positive: bool) -> str:
    return f"{'' if positive else '-'}{name}/{arity}"


def empty_signatures(program: str) -> list[str]:
    ctl = _grounded(program)
    atoms = ctl.symbolic_atoms
    empty = []
    for name, arity, positive in atoms.signatures:
        if not any(True for _ in atoms.by_signature(name, arity, positive)):
            empty.append(_signature_name(name, arity, positive))
    return sorted(empty)


def literals(program: str, atoms: Iterable[str]) -> dict[str, Optional[int]]:
    ctl = _grounded(program)
    table = ctl.symbolic_atoms
    result: dict[str, Optional[int]] = {}
    for text in atoms:
        entry = table[clingo.parse_term(text)]
        result[text] = None if entry is None else entry.literal
    return result


def facts_before_after(program: str) -> tuple[list[str], list[str]]:
    ctl = _grounded(program)
    before = sorted(str(a.symbol) for a in ctl.symbolic_atoms if a.is_fact)
    ctl.solve()
    ctl.cleanup()
    after = sorted(str(a.symbol) for a in ctl.symbolic_atoms if a.is_fact)
    return before, after
