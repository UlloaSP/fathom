"""application: tu propio ejecutable al estilo clingo.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/application
También puedes probarlo a mano:  python clingo_app.py items.lp 0 --max-size=2
"""
from __future__ import annotations

import sys
from typing import Callable, Optional, Sequence

import clingo
from clingo.application import Application, ApplicationOptions, Flag, clingo_main


class SubsetApp(Application):
    """Enumera subconjuntos de los ítems `item/1` definidos en los ficheros de entrada.

    Atributos que los tests consultan:
      min_size, max_size  valores de las opciones (0 y None por defecto)
      show_size           Flag de --show-size
      models              answer sets encontrados (átomos visibles, ordenados)
      messages            lista de (MessageCode, texto) capturados por logger
    """

    program_name = "subconjuntos"
    version = "1.0"

    def __init__(self) -> None:
        raise NotImplementedError("Tarea 1: implementa SubsetApp.__init__")

    def main(self, control: clingo.Control, files: Sequence[str]) -> None:
        raise NotImplementedError("Tarea 1: implementa SubsetApp.main")

    # Tarea 2: register_options
    # Tarea 3: validate_options
    # Tarea 4: print_model
    # Tarea 5: logger


def run(args: Sequence[str]) -> tuple[int, SubsetApp]:
    """Ejecuta SubsetApp con `args` y devuelve (código de salida, aplicación)."""
    raise NotImplementedError("Tarea 1: implementa run")


if __name__ == "__main__":
    sys.exit(clingo_main(SubsetApp(), sys.argv[1:]))
