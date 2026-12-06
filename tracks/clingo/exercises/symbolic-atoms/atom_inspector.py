"""symbolic-atoms: la tabla de átomos del grounder.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/symbolic-atoms
"""
from __future__ import annotations

from typing import Iterable, Optional

import clingo


def atom_table(program: str) -> list[tuple[str, str]]:
    """Lista ordenada de pares (átomo, tipo) tras instanciar `program`.

    El tipo es "fact", "external" o "rule".
    """
    raise NotImplementedError("Tarea 1: implementa atom_table")


def empty_signatures(program: str) -> list[str]:
    """Firmas que aparecen en el programa pero no tienen ningún átomo instanciado.

    Formato "nombre/aridad", con un "-" delante si la firma es negativa
    (negación clásica). Lista ordenada.
    """
    raise NotImplementedError("Tarea 2: implementa empty_signatures")


def literals(program: str, atoms: Iterable[str]) -> dict[str, Optional[int]]:
    """Literal del solver de cada átomo de `atoms`, o None si no está instanciado."""
    raise NotImplementedError("Tarea 3: implementa literals")


def facts_before_after(program: str) -> tuple[list[str], list[str]]:
    """Hechos de la tabla justo tras el grounding y tras resolver y limpiar."""
    raise NotImplementedError("Tarea 4: implementa facts_before_after")
