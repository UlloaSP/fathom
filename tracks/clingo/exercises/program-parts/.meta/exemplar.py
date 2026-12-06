"""Solución de referencia de program-parts."""
from __future__ import annotations

from typing import Optional, Sequence, Union

import clingo
from clingo import Function, Number

Arg = Union[int, str]


def _to_symbol(value: Arg) -> clingo.Symbol:
    # bool es subclase de int: lo descartamos antes para no convertir True en 1.
    if isinstance(value, bool):
        raise TypeError("los booleanos no son argumentos válidos")
    if isinstance(value, int):
        return Number(value)
    if isinstance(value, str):
        return Function(value)
    raise TypeError(f"argumento no soportado: {value!r}")


def _shown_models(ctl: clingo.Control) -> list[list[str]]:
    found: list[list[str]] = []
    ctl.solve(on_model=lambda m: found.append(sorted(str(s) for s in m.symbols(shown=True))))
    return sorted(found)


def ground_parts(program: str, parts: Sequence[tuple[str, Sequence[Arg]]]) -> list[list[str]]:
    ctl = clingo.Control(["0"])
    ctl.add(program)
    ctl.ground([(name, [_to_symbol(a) for a in args]) for name, args in parts])
    return _shown_models(ctl)


def steps_until(program: str, n: int) -> list[Optional[list[str]]]:
    ctl = clingo.Control()
    ctl.add(program)
    snapshots: list[Optional[list[str]]] = []
    for t in range(n + 1):
        parts = [("base", [])] if t == 0 else [("step", [Number(t)])]
        ctl.ground(parts)
        models = _shown_models(ctl)
        snapshots.append(models[0] if models else None)
    return snapshots


class StepGrounder:
    def __init__(self, program: str) -> None:
        self._ctl = clingo.Control(["0"])
        self._ctl.add(program)
        self._done: set[tuple[str, tuple[clingo.Symbol, ...]]] = set()

    def ground(self, name: str, *args: Arg) -> bool:
        symbols = tuple(_to_symbol(a) for a in args)
        key = (name, symbols)  # los Symbol son hashables y comparables
        if key in self._done:
            return False
        self._ctl.ground([(name, list(symbols))])
        self._done.add(key)
        return True

    def solve(self) -> list[list[str]]:
        return _shown_models(self._ctl)


def next_step_domain(program: str, next_part: str, cleanup: bool) -> list[str]:
    ctl = clingo.Control(["0"])
    ctl.enable_cleanup = cleanup
    ctl.add(program)
    ctl.ground([("base", [])])
    ctl.solve()
    ctl.ground([(next_part, [])])
    return sorted(str(atom.symbol) for atom in ctl.symbolic_atoms)
