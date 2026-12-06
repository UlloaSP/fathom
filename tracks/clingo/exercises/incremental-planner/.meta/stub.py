"""incremental-planner: el bucle incremental sobre un único Control.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/incremental-planner
"""
from __future__ import annotations

from typing import Iterable, NamedTuple, Optional

import clingo

# Codificación del robot de la tarea 3. No hace falta que la modifiques.
ROBOT_ENCODING = """
#program base.
#defined wall/2.
#defined move/2.
cell(X,Y) :- X = 0..W-1, Y = 0..H-1, size(W,H), not wall(X,Y).
at(X,Y,0) :- start(X,Y).
dir(up,0,1). dir(down,0,-1). dir(left,-1,0). dir(right,1,0).

#program step(t).
1 { move(D,t) : dir(D,_,_) } 1.
at(X+DX,Y+DY,t) :- at(X,Y,t-1), move(D,t), dir(D,DX,DY).
:- at(X,Y,t), not cell(X,Y).

#program check(t).
#external query(t).
:- query(t), goal(X,Y), not at(X,Y,t).

#show move/2.
"""


class Plan(NamedTuple):
    horizon: int        # número de pasos del plan
    atoms: list[str]    # símbolos visibles del modelo encontrado, ordenados


def parts_for_step(t: int) -> list[tuple[str, list[clingo.Symbol]]]:
    """Partes que hay que instanciar en el paso t del bucle incremental."""
    raise NotImplementedError("Tarea 1: implementa parts_for_step")


def solve_incremental(program: str, max_horizon: int, min_horizon: int = 0) -> Optional[Plan]:
    """Busca el horizonte más pequeño (entre min_horizon y max_horizon) con solución.

    Usa un único Control. Devuelve un Plan o None si no hay solución dentro
    del límite. El parámetro min_horizon corresponde a la tarea 4.
    """
    raise NotImplementedError("Tareas 2 y 4: implementa solve_incremental")


def robot_plan(width: int, height: int, walls: Iterable[tuple[int, int]],
               start: tuple[int, int], goal: tuple[int, int],
               max_horizon: int) -> Optional[list[str]]:
    """Plan más corto del robot como lista de movimientos ordenada por tiempo."""
    raise NotImplementedError("Tarea 3: implementa robot_plan")
