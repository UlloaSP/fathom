"""Solución de referencia de model-anatomy."""
from __future__ import annotations

from typing import Optional

import clingo


def _strs(symbols) -> list[str]:
    return sorted(str(s) for s in symbols)


def anatomy(program: str) -> list[dict[str, list[str]]]:
    ctl = clingo.Control(["0"])
    ctl.add(program)
    ctl.ground()
    found = []

    def on_model(m: clingo.Model) -> None:
        found.append({
            "atoms": _strs(m.symbols(atoms=True)),
            "terms": _strs(m.symbols(terms=True)),
            "shown": _strs(m.symbols(shown=True)),
            "false": _strs(m.symbols(atoms=True, complement=True)),
        })

    ctl.solve(on_model=on_model)
    return sorted(found, key=lambda d: d["atoms"])


def count_models_with(program: str, atom: str) -> int:
    target = clingo.parse_term(atom)
    ctl = clingo.Control(["0"])
    ctl.add(program)
    ctl.ground()
    count = 0

    def on_model(m: clingo.Model) -> None:
        nonlocal count
        if m.contains(target):
            count += 1

    ctl.solve(on_model=on_model)
    return count


def truth_table(program: str, literals: list[str]) -> list[tuple[bool, ...]]:
    ctl = clingo.Control(["0"])
    ctl.add(program)
    ctl.ground()

    parsed = []
    for text in literals:
        text = text.strip()
        negated = text.startswith("not ")
        symbol = clingo.parse_term(text[4:] if negated else text)
        parsed.append((symbol, negated))

    rows = []

    def on_model(m: clingo.Model) -> None:
        atoms = m.context.symbolic_atoms
        row = []
        for symbol, negated in parsed:
            entry = atoms[symbol]
            if entry is None:
                # El átomo no existe tras el grounding: es falso en todo modelo.
                row.append(negated)
                continue
            literal = -entry.literal if negated else entry.literal
            row.append(m.is_true(literal))
        rows.append(tuple(row))

    ctl.solve(on_model=on_model)
    return sorted(rows)


def consequences(program: str, kind: str) -> Optional[list[str]]:
    if kind not in ("brave", "cautious"):
        raise ValueError(f"tipo de consecuencia desconocido: {kind!r}")
    ctl = clingo.Control(["0", f"--enum-mode={kind}"])
    ctl.add(program)
    ctl.ground()
    last: list[list[str]] = []
    ctl.solve(on_last=lambda m: last.append(_strs(m.symbols(shown=True))))
    return last[0] if last else None


def model_metadata(program: str, threads: int = 1) -> list[dict]:
    ctl = clingo.Control(["0", f"--parallel-mode={threads}"])
    ctl.add(program)
    ctl.ground()
    found = []
    ctl.solve(on_model=lambda m: found.append({
        "number": m.number,
        "thread_id": m.thread_id,
        "type": m.type.name,
    }))
    return sorted(found, key=lambda d: d["number"])
