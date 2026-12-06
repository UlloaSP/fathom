"""program-parts: programas divididos en partes con #program.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/program-parts
"""
from __future__ import annotations

from typing import Optional, Sequence, Union

import clingo

Arg = Union[int, str]


def ground_parts(program: str, parts: Sequence[tuple[str, Sequence[Arg]]]) -> list[list[str]]:
    """Instancia las partes indicadas y devuelve todos los answer sets.

    `parts` es una lista de pares (nombre, argumentos). Cada argumento es un
    int (número) o un str (constante simbólica). Los answer sets se devuelven
    como en hello-control: listas ordenadas de símbolos visibles, ordenadas.
    """
    raise NotImplementedError("Tarea 1: implementa ground_parts")


def steps_until(program: str, n: int) -> list[Optional[list[str]]]:
    """Instancia base y luego step(1), ..., step(n) en un mismo Control.

    Resuelve después de cada grounding y devuelve, por cada paso 0..n, el
    único answer set (lista ordenada de símbolos visibles) o None si no hay.
    """
    raise NotImplementedError("Tarea 2: implementa steps_until")


class StepGrounder:
    """Envoltorio sobre un Control que nunca instancia dos veces la misma parte."""

    def __init__(self, program: str) -> None:
        raise NotImplementedError("Tarea 3: implementa StepGrounder")

    def ground(self, name: str, *args: Arg) -> bool:
        """Instancia (name, args) si es nueva. Devuelve True si la instanció."""
        raise NotImplementedError("Tarea 3: implementa StepGrounder.ground")

    def solve(self) -> list[list[str]]:
        """Todos los answer sets del programa instanciado hasta ahora."""
        raise NotImplementedError("Tarea 3: implementa StepGrounder.solve")


def next_step_domain(program: str, next_part: str, cleanup: bool) -> list[str]:
    """Instancia base, resuelve, instancia `next_part` y devuelve el dominio.

    El dominio es la lista ordenada (como cadenas) de los átomos que hay en
    ctl.symbolic_atoms al final. `cleanup` activa o desactiva la limpieza
    automática del Control.
    """
    raise NotImplementedError("Tarea 4: implementa next_step_domain")
