"""difference-logic: práctica final de propagadores.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/difference-logic
"""
from __future__ import annotations

from typing import Hashable, Optional, Sequence

import clingo

# La gramática ya está escrita: tu trabajo empieza al leer sus átomos.
THEORY = """
#theory dl {
    constant { - : 1, unary };
    diff_term { - : 1, binary, left };
    &diff/0 : diff_term, {<=}, constant, any
}.
"""

# (origen, destino, peso, etiqueta): d(destino) <= d(origen) + peso
Edge = tuple[str, str, int, Hashable]


def parse_diff(atom: clingo.TheoryAtom) -> tuple[str, str, int]:
    """Convierte `&diff{ x - y } <= c` en la tupla (str(x), str(y), c)."""
    raise NotImplementedError("Tarea 1: implementa parse_diff")


def negative_cycle(edges: Sequence[Edge]) -> tuple[Optional[list[Hashable]], dict[str, int]]:
    """Bellman-Ford con fuente virtual.

    Devuelve (None, distancias) si no hay ciclo negativo, o
    (etiquetas de las aristas de un ciclo negativo, cualquier cosa) si lo hay.
    """
    raise NotImplementedError("Tarea 2: implementa negative_cycle")


class DifferenceLogic:
    """Propagador que rechaza conjuntos inconsistentes de &diff activos.

    Atributo que usa solve_dl:
      values[thread_id]  dict {variable: valor} de la última asignación aceptada
                         en ese hilo, desplazada para que el mínimo sea 0.
    """

    def __init__(self) -> None:
        raise NotImplementedError("Tarea 3: implementa DifferenceLogic.__init__")

    def init(self, init: clingo.PropagateInit) -> None:
        raise NotImplementedError("Tarea 3: implementa DifferenceLogic.init")

    def check(self, control: clingo.PropagateControl) -> None:
        raise NotImplementedError("Tarea 3: implementa DifferenceLogic.check")


def solve_dl(program: str, threads: int = 1) -> list[tuple[list[str], dict[str, int]]]:
    """Todos los answer sets como (átomos visibles ordenados, valores), ordenados por los átomos."""
    raise NotImplementedError("Tarea 4: implementa solve_dl")
