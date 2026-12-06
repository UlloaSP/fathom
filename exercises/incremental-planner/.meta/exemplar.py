"""Solución de referencia de incremental-planner."""
from __future__ import annotations

from typing import Iterable, NamedTuple, Optional

import clingo
from clingo import Function, Number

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
    horizon: int
    atoms: list[str]


def parts_for_step(t: int) -> list[tuple[str, list[clingo.Symbol]]]:
    if t == 0:
        return [("base", []), ("check", [Number(0)])]
    return [("step", [Number(t)]), ("check", [Number(t)])]


def solve_incremental(program: str, max_horizon: int, min_horizon: int = 0) -> Optional[Plan]:
    ctl = clingo.Control()
    ctl.add(program)

    # Pasos que no hace falta resolver: se instancian todos juntos.
    if min_horizon > 0:
        batch = [p for t in range(min(min_horizon, max_horizon + 1)) for p in parts_for_step(t)]
        ctl.ground(batch)

    for t in range(min_horizon, max_horizon + 1):
        ctl.ground(parts_for_step(t))
        query = Function("query", [Number(t)])
        ctl.assign_external(query, True)
        found: list[list[str]] = []
        result = ctl.solve(on_model=lambda m: found.append(sorted(str(s) for s in m.symbols(shown=True))))
        if result.satisfiable:
            return Plan(t, found[-1])
        # Sin esto, la restricción de la meta en t seguiría activa para siempre.
        ctl.release_external(query)
    return None


def _instance(width: int, height: int, walls: Iterable[tuple[int, int]],
              start: tuple[int, int], goal: tuple[int, int]) -> str:
    facts = [Function("size", [Number(width), Number(height)]),
             Function("start", [Number(start[0]), Number(start[1])]),
             Function("goal", [Number(goal[0]), Number(goal[1])])]
    facts += [Function("wall", [Number(x), Number(y)]) for x, y in walls]
    return "\n".join(f"{f}." for f in facts)


def robot_plan(width: int, height: int, walls: Iterable[tuple[int, int]],
               start: tuple[int, int], goal: tuple[int, int],
               max_horizon: int) -> Optional[list[str]]:
    program = ROBOT_ENCODING + "\n#program base.\n" + _instance(width, height, walls, start, goal)
    plan = solve_incremental(program, max_horizon)
    if plan is None:
        return None
    moves = []
    for text in plan.atoms:
        atom = clingo.parse_term(text)
        if atom.match("move", 2):
            direction, time = atom.arguments
            moves.append((time.number, direction.name))
    return [name for _, name in sorted(moves)]
