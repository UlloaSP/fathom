"""Solución de referencia de externals."""
from __future__ import annotations

from typing import Mapping, Optional, Sequence, Union

import clingo
from clingo import Number, parse_term

Value = Union[bool, None, str]


def _models(ctl: clingo.Control) -> list[list[str]]:
    found: list[list[str]] = []
    ctl.solve(on_model=lambda m: found.append(sorted(str(s) for s in m.symbols(shown=True))))
    return sorted(found)


def _apply(ctl: clingo.Control, atom: str, value: Value) -> None:
    symbol = parse_term(atom)
    if value == "release":
        ctl.release_external(symbol)
    elif value is None or isinstance(value, bool):
        ctl.assign_external(symbol, value)
    else:
        raise ValueError(f"valor no válido para un externo: {value!r}")


def scenario_models(program: str, scenarios: Sequence[Mapping[str, Value]]) -> list[list[list[str]]]:
    ctl = clingo.Control(["0"])
    ctl.add(program)
    ctl.ground()
    results = []
    for scenario in scenarios:
        for atom, value in scenario.items():
            _apply(ctl, atom, value)
        results.append(_models(ctl))
    return results


def literal_models(program: str, atom: str, negate: bool) -> list[list[str]]:
    ctl = clingo.Control(["0"])
    ctl.add(program)
    ctl.ground()
    entry = ctl.symbolic_atoms[parse_term(atom)]
    if entry is None or not entry.is_external:
        raise KeyError(atom)
    literal = -entry.literal if negate else entry.literal
    ctl.assign_external(literal, True)
    return _models(ctl)


class Switchboard:
    def __init__(self, program: str) -> None:
        self._ctl = clingo.Control(["0"])
        self._ctl.add(program)
        self._ctl.ground()

    def externals(self) -> list[str]:
        return sorted(str(a.symbol) for a in self._ctl.symbolic_atoms if a.is_external)

    def set(self, atom: str, value: Value) -> bool:
        entry = self._ctl.symbolic_atoms[parse_term(atom)]
        if entry is None or not entry.is_external:
            return False
        _apply(self._ctl, atom, value)
        return True

    def add_part(self, name: str, *args: int) -> None:
        self._ctl.ground([(name, [Number(a) for a in args])])

    def models(self) -> list[list[str]]:
        return _models(self._ctl)
