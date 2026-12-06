"""Solución de referencia de configuration."""
from __future__ import annotations

from typing import Optional

import clingo
from clingo.configuration import Configuration


def config_tree(ctl: clingo.Control) -> dict[str, Optional[str]]:
    flat: dict[str, Optional[str]] = {}

    def walk(node: Configuration, prefix: str) -> None:
        for key in node.keys:
            value = getattr(node, key)
            path = prefix + key
            if value is None or isinstance(value, str):
                flat[path] = value
            elif value.is_array:
                for i in range(len(value)):
                    walk(value[i], f"{path}.{i}.")
            else:
                walk(value, path + ".")

    walk(ctl.configuration, "")
    return flat


def _resolve(ctl: clingo.Control, path: str) -> tuple[Configuration, str]:
    """Devuelve el nodo padre y el nombre de la hoja de una ruta con puntos."""
    *parents, leaf = path.split(".")
    node = ctl.configuration
    for part in parents:
        if part.isdigit():
            if not node.is_array or int(part) >= len(node):
                raise KeyError(path)
            node = node[int(part)]
        else:
            if node.keys is None or part not in node.keys:
                raise KeyError(path)
            node = getattr(node, part)
            if not isinstance(node, Configuration):
                raise KeyError(path)
    if node.keys is None or leaf not in node.keys:
        raise KeyError(path)
    return node, leaf


def describe(ctl: clingo.Control, path: str) -> str:
    node, leaf = _resolve(ctl, path)
    return node.description(leaf)


def _to_option(value: object) -> str:
    if isinstance(value, bool):
        return "1" if value else "0"
    return str(value)


def set_options(ctl: clingo.Control, options: dict[str, object]) -> None:
    for path, value in options.items():
        node, leaf = _resolve(ctl, path)
        try:
            setattr(node, leaf, _to_option(value))
        except RuntimeError as exc:
            raise ValueError(f"valor no válido para {path}: {value!r}") from exc


def consequences(program: str, mode: str) -> list[str]:
    if mode not in ("brave", "cautious"):
        raise ValueError(f"modo desconocido: {mode!r}")
    ctl = clingo.Control()
    ctl.configuration.solve.models = "0"
    ctl.configuration.solve.enum_mode = mode
    ctl.add(program)
    ctl.ground()
    last: list[str] = []

    def on_model(model: clingo.Model) -> None:
        nonlocal last
        last = sorted(str(s) for s in model.symbols(shown=True))

    result = ctl.solve(on_model=on_model)
    if result.unsatisfiable:
        raise ValueError("el programa no tiene answer sets")
    return last


def thread_heuristics(heuristics: list[str]) -> list[str]:
    ctl = clingo.Control([f"--parallel-mode={len(heuristics)}"])
    solvers = ctl.configuration.solver
    for i, heuristic in enumerate(heuristics):
        solvers[i].heuristic = heuristic
    return [solvers[i].heuristic for i in range(len(solvers))]
