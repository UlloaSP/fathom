"""externals: átomos abiertos entre llamadas a solve.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/externals
"""
from __future__ import annotations

from typing import Mapping, Sequence, Union

import clingo

# Valor de un externo: True, False, None (libre) o la cadena "release".
Value = Union[bool, None, str]


def scenario_models(program: str, scenarios: Sequence[Mapping[str, Value]]) -> list[list[list[str]]]:
    """Instancia `program` una vez y resuelve una vez por escenario.

    Cada escenario es un diccionario {átomo_como_texto: valor}. Las
    asignaciones se aplican sobre el mismo Control y se acumulan de un
    escenario al siguiente. Devuelve, por escenario, todos los answer sets
    (listas ordenadas de símbolos visibles), ordenados.
    """
    raise NotImplementedError("Tareas 1 y 2: implementa scenario_models")


def literal_models(program: str, atom: str, negate: bool) -> list[list[str]]:
    """Asigna True al literal del externo `atom` (o a su negación si `negate`).

    Usa el literal entero del solver, no el símbolo. Devuelve todos los
    answer sets ordenados. Lanza KeyError si `atom` no es un externo.
    """
    raise NotImplementedError("Tarea 3: implementa literal_models")


class Switchboard:
    """Panel de control de los externos de un programa."""

    def __init__(self, program: str) -> None:
        raise NotImplementedError("Tarea 4: implementa Switchboard")

    def externals(self) -> list[str]:
        """Átomos que ahora mismo son externos, como cadenas ordenadas."""
        raise NotImplementedError("Tarea 4: implementa Switchboard.externals")

    def set(self, atom: str, value: Value) -> bool:
        """Aplica `value` a `atom`. Devuelve False si `atom` no es externo."""
        raise NotImplementedError("Tarea 4: implementa Switchboard.set")

    def add_part(self, name: str, *args: int) -> None:
        """Instancia la parte `name` con argumentos numéricos."""
        raise NotImplementedError("Tarea 4: implementa Switchboard.add_part")

    def models(self) -> list[list[str]]:
        """Todos los answer sets actuales, ordenados."""
        raise NotImplementedError("Tarea 4: implementa Switchboard.models")
