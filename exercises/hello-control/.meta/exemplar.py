"""Solución de referencia de hello-control."""
from __future__ import annotations

from typing import Iterable, Optional

import clingo


def _collect(ctl: clingo.Control, *, atoms: bool = False) -> list[list[str]]:
    found: list[list[str]] = []

    def on_model(model: clingo.Model) -> None:
        # El Model solo vive dentro de este callback: copiamos ya los símbolos
        # a cadenas de Python, que sí sobreviven.
        symbols = model.symbols(atoms=True) if atoms else model.symbols(shown=True)
        found.append(sorted(str(s) for s in symbols))

    ctl.solve(on_model=on_model)
    return sorted(found)


def answer_sets(program: str) -> list[list[str]]:
    ctl = clingo.Control(["0"])
    ctl.add(program)
    ctl.ground()
    return _collect(ctl)


def first_answer_set(program: str) -> Optional[list[str]]:
    ctl = clingo.Control()  # sin argumentos: clingo para en el primer modelo
    ctl.add(program)
    ctl.ground()
    models = _collect(ctl)
    return models[0] if models else None


def answer_sets_from_files(paths: Iterable[str]) -> list[list[str]]:
    ctl = clingo.Control(["0"])
    for path in paths:
        ctl.load(str(path))
    ctl.ground()
    return _collect(ctl)


def all_atoms(program: str) -> list[list[str]]:
    ctl = clingo.Control(["0"])
    ctl.add(program)
    ctl.ground()
    return _collect(ctl, atoms=True)
