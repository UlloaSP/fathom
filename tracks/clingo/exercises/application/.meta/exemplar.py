"""Solución de referencia de application."""
from __future__ import annotations

import sys
from typing import Callable, Optional, Sequence

import clingo
from clingo.application import Application, ApplicationOptions, Flag, clingo_main


class SubsetApp(Application):
    """Enumera subconjuntos de los ítems `item/1` definidos en los ficheros de entrada."""

    program_name = "subconjuntos"
    version = "1.0"

    def __init__(self) -> None:
        self.min_size = 0
        self.max_size: Optional[int] = None
        self.show_size = Flag(False)
        self.models: list[list[str]] = []
        self.messages: list[tuple[clingo.MessageCode, str]] = []

    # -- Tarea 1 -----------------------------------------------------------
    def main(self, control: clingo.Control, files: Sequence[str]) -> None:
        for path in files:
            control.load(path)
        control.add("{ selected(X) : item(X) }.\n#show selected/1.")
        if self.min_size > 0:
            control.add(f":- #count {{ X : selected(X) }} < {self.min_size}.")
        if self.max_size is not None:
            control.add(f":- #count {{ X : selected(X) }} > {self.max_size}.")
        control.ground()
        control.solve(on_model=self._on_model)

    def _on_model(self, model: clingo.Model) -> None:
        self.models.append(sorted(str(s) for s in model.symbols(shown=True)))

    # -- Tarea 2 -----------------------------------------------------------
    def register_options(self, options: ApplicationOptions) -> None:
        group = "Subconjuntos"
        options.add(group, "min-size", "Tamaño mínimo del subconjunto", self._parse_min, argument="<n>")
        options.add(group, "max-size", "Tamaño máximo del subconjunto", self._parse_max, argument="<n>")
        options.add_flag(group, "show-size", "Imprime el tamaño de cada modelo", self.show_size)

    @staticmethod
    def _non_negative(value: str) -> Optional[int]:
        try:
            number = int(value)
        except ValueError:
            return None
        return number if number >= 0 else None

    def _parse_min(self, value: str) -> bool:
        number = self._non_negative(value)
        if number is None:
            return False
        self.min_size = number
        return True

    def _parse_max(self, value: str) -> bool:
        number = self._non_negative(value)
        if number is None:
            return False
        self.max_size = number
        return True

    # -- Tarea 3 -----------------------------------------------------------
    def validate_options(self) -> bool:
        return self.max_size is None or self.min_size <= self.max_size

    # -- Tarea 4 -----------------------------------------------------------
    def print_model(self, model: clingo.Model, printer: Callable[[], None]) -> None:
        # No llamamos a printer(): escribe en el búfer de C y saldría desordenado
        # respecto a nuestros print. Imprimimos el modelo nosotros mismos.
        symbols = model.symbols(shown=True)
        print(" ".join(str(s) for s in symbols))
        if self.show_size.flag:
            print(f"elementos: {len(symbols)}")

    # -- Tarea 5 -----------------------------------------------------------
    def logger(self, code: clingo.MessageCode, message: str) -> None:
        self.messages.append((code, message))


def run(args: Sequence[str]) -> tuple[int, SubsetApp]:
    app = SubsetApp()
    code = clingo_main(app, list(args))
    return code, app


if __name__ == "__main__":
    sys.exit(clingo_main(SubsetApp(), sys.argv[1:]))
