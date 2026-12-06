"""Solución de referencia de grounding-context."""
from __future__ import annotations

import math
import re
from typing import Any, Callable, Optional

import clingo
from clingo import Number, String, SymbolType, Tuple_
from clingo.script import enable_python


class MathContext:
    def gcd(self, a: clingo.Symbol, b: clingo.Symbol) -> clingo.Symbol:
        return Number(math.gcd(a.number, b.number))

    def divisors(self, n: clingo.Symbol) -> list[clingo.Symbol]:
        value = n.number
        if value <= 0:
            raise ValueError(f"divisors necesita un entero positivo, no {value}")
        return [Number(d) for d in range(1, value + 1) if value % d == 0]

    def words(self, s: clingo.Symbol) -> list[clingo.Symbol]:
        return [String(w) for w in s.string.split()]


def to_symbol(value: Any) -> clingo.Symbol:
    if isinstance(value, clingo.Symbol):
        return value
    if isinstance(value, bool):
        raise TypeError("los booleanos no tienen equivalente en clingo")
    if isinstance(value, int):
        return Number(value)
    if isinstance(value, str):
        return String(value)
    if isinstance(value, tuple):
        return Tuple_([to_symbol(v) for v in value])
    raise TypeError(f"no sé convertir {value!r} en Symbol")


def _to_python(symbol: clingo.Symbol) -> Any:
    if symbol.type == SymbolType.Number:
        return symbol.number
    if symbol.type == SymbolType.String:
        return symbol.string
    return symbol


class PyContext:
    def __init__(self, **functions: Callable[..., Any]) -> None:
        self._functions = functions

    def __getattr__(self, name: str) -> Callable[..., Any]:
        # __getattr__ solo se llama si el atributo no existe por la vía normal.
        try:
            function = self._functions[name]
        except KeyError:
            raise AttributeError(name) from None

        def wrapper(*args: clingo.Symbol):
            result = function(*(_to_python(a) for a in args))
            if isinstance(result, list):
                return [to_symbol(v) for v in result]
            return to_symbol(result)

        return wrapper


_UNDEFINED = re.compile(r"function '([^']+)' not found")


def undefined_functions(program: str) -> list[str]:
    names: set[str] = set()

    def logger(code: clingo.MessageCode, message: str) -> None:
        if code == clingo.MessageCode.OperationUndefined:
            match = _UNDEFINED.search(message)
            if match:
                names.add(match.group(1))

    ctl = clingo.Control(logger=logger)
    ctl.add(program)
    ctl.ground()
    return sorted(names)


def ground_with_script(program: str, context: Optional[object] = None) -> list[list[str]]:
    enable_python()
    ctl = clingo.Control(["0"])
    ctl.add(program)
    ctl.ground(context=context)
    found: list[list[str]] = []
    ctl.solve(on_model=lambda m: found.append(sorted(str(s) for s in m.symbols(shown=True))))
    return sorted(found)
