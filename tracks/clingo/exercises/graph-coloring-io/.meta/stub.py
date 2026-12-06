"""graph-coloring-io: colorear grafos de ida y vuelta.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/graph-coloring-io
"""
from __future__ import annotations

from typing import Any, Hashable, Iterable, Mapping, Optional

import clingo
from clingo import Function, Number, String, Symbol, SymbolType, Tuple_

# La codificación ya está escrita: tu trabajo es todo lo que la rodea.
ENCODING = """
1 { assign(N,C) : color(C) } 1 :- node(N).
:- edge(U,V), assign(U,C), assign(V,C).
#show assign/2.
"""

Graph = Mapping[Hashable, Iterable[Hashable]]


def graph_facts(graph: Graph, colors: Iterable[Any]) -> str:
    """Hechos node/1, edge/2 y color/1 del grafo y la paleta (tarea 1)."""
    raise NotImplementedError("Tarea 1: implementa graph_facts")


def colorings(graph: Graph, colors: Iterable[Any], limit: int = 0) -> list[dict]:
    """Coloreados válidos como diccionarios nodo -> color (tarea 2)."""
    raise NotImplementedError("Tarea 2: implementa colorings")


def extend_coloring(graph: Graph, colors: Iterable[Any], partial: Mapping[Any, Any]) -> Optional[dict]:
    """Un coloreado completo que respete `partial`, o None (tarea 3)."""
    raise NotImplementedError("Tarea 3: implementa extend_coloring")


def chromatic_number(graph: Graph) -> Optional[int]:
    """El menor número de colores que basta, o None si ninguno basta (tarea 4)."""
    raise NotImplementedError("Tarea 4: implementa chromatic_number")
