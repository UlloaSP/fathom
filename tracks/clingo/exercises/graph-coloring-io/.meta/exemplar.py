"""Solución de referencia de graph-coloring-io."""
from __future__ import annotations

from typing import Any, Hashable, Iterable, Mapping, Optional

import clingo
from clingo import Function, Number, String, Symbol, SymbolType, Tuple_

ENCODING = """
1 { assign(N,C) : color(C) } 1 :- node(N).
:- edge(U,V), assign(U,C), assign(V,C).
#show assign/2.
"""

Graph = Mapping[Hashable, Iterable[Hashable]]


# --- Conversión entre Python y símbolos ---------------------------------------

def to_symbol(value: Any) -> Symbol:
    if isinstance(value, bool):
        raise TypeError("los booleanos no son valores válidos")
    if isinstance(value, int):
        return Number(value)
    if isinstance(value, str):
        return String(value)
    if isinstance(value, tuple):
        return Tuple_([to_symbol(v) for v in value])
    raise TypeError(f"valor no admitido: {value!r}")


def from_symbol(symbol: Symbol) -> Any:
    if symbol.type == SymbolType.Number:
        return symbol.number
    if symbol.type == SymbolType.String:
        return symbol.string
    if symbol.type == SymbolType.Function and symbol.name == "":
        return tuple(from_symbol(a) for a in symbol.arguments)
    raise ValueError(f"símbolo inesperado: {symbol}")


def _fact(name: str, *values: Any) -> str:
    return f"{Function(name, [to_symbol(v) for v in values])}."


# --- Tarea 1 ------------------------------------------------------------------

def graph_facts(graph: Graph, colors: Iterable[Any]) -> str:
    nodes: dict[Any, None] = {}
    edges: list[tuple[Any, Any]] = []
    for u, neighbours in graph.items():
        nodes.setdefault(u)
        for v in neighbours:
            nodes.setdefault(v)
            edges.append((u, v))
    lines = [_fact("node", n) for n in nodes]
    lines += [_fact("edge", u, v) for u, v in edges]
    lines += [_fact("color", c) for c in colors]
    return "\n".join(lines)


# --- Tarea 2 ------------------------------------------------------------------

def _solve(program: str, limit: int) -> list[dict]:
    ctl = clingo.Control([f"--models={limit}"])
    ctl.add(ENCODING)
    ctl.add(program)
    ctl.ground()
    found: list[dict] = []

    def on_model(model: clingo.Model) -> None:
        coloring = {}
        for atom in model.symbols(shown=True):
            if atom.match("assign", 2):
                node, color = atom.arguments
                coloring[from_symbol(node)] = from_symbol(color)
        found.append(coloring)

    ctl.solve(on_model=on_model)
    return found


def colorings(graph: Graph, colors: Iterable[Any], limit: int = 0) -> list[dict]:
    return _solve(graph_facts(graph, colors), limit)


# --- Tarea 3 ------------------------------------------------------------------

def extend_coloring(graph: Graph, colors: Iterable[Any], partial: Mapping[Any, Any]) -> Optional[dict]:
    colors = list(colors)
    nodes = set(graph)
    for neighbours in graph.values():
        nodes.update(neighbours)
    for node, color in partial.items():
        if node not in nodes:
            raise ValueError(f"{node!r} no es un nodo del grafo")
        if color not in colors:
            raise ValueError(f"{color!r} no es uno de los colores")
    program = graph_facts(graph, colors)
    fixed = "\n".join(_fact("fixed", n, c) for n, c in partial.items())
    program += "\n" + fixed + "\n:- fixed(N,C), not assign(N,C).\n"
    result = _solve(program, 1)
    return result[0] if result else None


# --- Tarea 4 ------------------------------------------------------------------

def chromatic_number(graph: Graph) -> Optional[int]:
    nodes = set(graph)
    for neighbours in graph.values():
        nodes.update(neighbours)
    for k in range(len(nodes) + 1):
        if colorings(graph, range(1, k + 1), limit=1):
            return k
    return None
