"""configuration: el árbol de configuración de clingo.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/configuration
"""
from __future__ import annotations

from typing import Optional

import clingo


def config_tree(ctl: clingo.Control) -> dict[str, Optional[str]]:
    """Aplana la configuración de `ctl` en un diccionario `ruta.con.puntos -> valor`.

    Los elementos de un array usan su índice como un segmento más
    (`solver.0.heuristic`). Las hojas sin valor aparecen como None.
    """
    raise NotImplementedError("Tarea 1: implementa config_tree")


def describe(ctl: clingo.Control, path: str) -> str:
    """Devuelve la descripción de la opción `path` (p. ej. "solve.models").

    Lanza KeyError si la ruta no existe.
    """
    raise NotImplementedError("Tarea 2: implementa describe")


def set_options(ctl: clingo.Control, options: dict[str, object]) -> None:
    """Asigna varias opciones por ruta.

    Acepta str, int y bool. Lanza KeyError si una ruta no existe y
    ValueError si clingo rechaza un valor.
    """
    raise NotImplementedError("Tarea 3: implementa set_options")


def consequences(program: str, mode: str) -> list[str]:
    """Consecuencias valientes ("brave") o cautas ("cautious") de `program`.

    Devuelve la lista ordenada de símbolos visibles. Lanza ValueError si
    `mode` no es válido o si el programa no tiene answer sets.
    """
    raise NotImplementedError("Tarea 4: implementa consequences")


def thread_heuristics(heuristics: list[str]) -> list[str]:
    """Crea un Control con un hilo por heurística, asigna a cada hilo la suya
    y devuelve las heurísticas tal como las lee de vuelta la configuración."""
    raise NotImplementedError("Tarea 5: implementa thread_heuristics")
