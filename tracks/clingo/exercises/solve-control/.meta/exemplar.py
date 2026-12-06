"""Solución de referencia de solve-control."""
from __future__ import annotations

from typing import Optional

import clingo


def _control(program: str, *args: str) -> clingo.Control:
    ctl = clingo.Control(["0", *args])
    ctl.add(program)
    ctl.ground()
    return ctl


def project_by_hand(program: str, name: str, arity: int) -> list[list[str]]:
    ctl = _control(program)
    found: list[list[str]] = []

    def on_model(model: clingo.Model) -> None:
        atoms = list(model.context.symbolic_atoms.by_signature(name, arity))
        true = [a for a in atoms if model.is_true(a.literal)]
        found.append(sorted(str(a.symbol) for a in true))
        if not atoms:
            return False  # sin átomos que proyectar solo hay una proyección: []
        # Cláusula de bloqueo: en los modelos siguientes, al menos un átomo
        # de la proyección debe cambiar de valor.
        model.context.add_clause([-a.literal if model.is_true(a.literal) else a.literal for a in atoms])
        return True

    ctl.solve(on_model=on_model)
    return sorted(found)


def project_builtin(program: str, name: str, arity: int) -> list[list[str]]:
    ctl = _control(program, "--project")
    ctl.add_project([a.symbol for a in ctl.symbolic_atoms.by_signature(name, arity)])
    found: list[list[str]] = []
    ctl.solve(on_model=lambda m: found.append(sorted(
        str(s) for s in m.symbols(atoms=True) if s.match(name, arity)
    )))
    return sorted(found)


def _is_minimal(candidate: frozenset, others: set) -> bool:
    return not any(other < candidate for other in others)


def minimal_models(program: str, name: str, arity: int) -> list[list[str]]:
    ctl = _control(program)
    found: set[frozenset] = set()

    def on_model(model: clingo.Model) -> None:
        true = [a for a in model.context.symbolic_atoms.by_signature(name, arity)
                if model.is_true(a.literal)]
        found.add(frozenset(str(a.symbol) for a in true))
        # Prohíbe cualquier modelo que contenga todos estos átomos: los
        # superconjuntos no pueden ser mínimos.
        model.context.add_nogood([a.literal for a in true])

    ctl.solve(on_model=on_model)
    # Un modelo encontrado antes que su subconjunto no se bloqueó: filtramos.
    return sorted(sorted(m) for m in found if _is_minimal(m, found))


def brave_by_hand(program: str) -> Optional[list[str]]:
    ctl = _control(program)
    seen: set[int] = set()
    names: dict[int, str] = {}
    any_model = False

    def on_model(model: clingo.Model) -> bool:
        nonlocal any_model
        any_model = True
        unseen = []
        for atom in model.context.symbolic_atoms:
            names[atom.literal] = str(atom.symbol)
            if model.is_true(atom.literal):
                seen.add(atom.literal)
            elif atom.literal not in seen:
                unseen.append(atom.literal)
        if not unseen:
            return False
        # El siguiente modelo debe aportar algún átomo nuevo.
        model.context.add_clause(unseen)
        return True

    ctl.solve(on_model=on_model)
    return sorted(names[l] for l in seen) if any_model else None


def cautious_by_hand(program: str) -> Optional[list[str]]:
    ctl = _control(program)
    candidates: Optional[dict[int, str]] = None

    def on_model(model: clingo.Model) -> bool:
        nonlocal candidates
        atoms = model.context.symbolic_atoms
        if candidates is None:
            candidates = {a.literal: str(a.symbol) for a in atoms if model.is_true(a.literal)}
        else:
            candidates = {l: n for l, n in candidates.items() if model.is_true(l)}
        if not candidates:
            return False
        # El siguiente modelo debe descartar algún candidato.
        model.context.add_clause([-l for l in candidates])
        return True

    ctl.solve(on_model=on_model)
    return None if candidates is None else sorted(candidates.values())
