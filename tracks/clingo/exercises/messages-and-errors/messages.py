"""messages-and-errors: lo que clingo te dice y cómo escucharlo.

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/messages-and-errors
"""
from __future__ import annotations

from typing import Iterable, Optional

import clingo
from clingo import MessageCode


class ProgramWarnings(Exception):
    """El programa produjo avisos que no estaban permitidos.

    Esta clase ya está hecha: úsala en la tarea 4.
    """

    def __init__(self, messages: list[tuple[MessageCode, str]]):
        self.messages = messages
        self.codes = {code for code, _ in messages}
        super().__init__(f"{len(messages)} aviso(s) no permitidos: " + ", ".join(sorted(c.name for c in self.codes)))


def capture(program: str) -> tuple[list[tuple[MessageCode, str]], Optional[str]]:
    """Añade y hace el grounding de `program` capturando todos los mensajes.

    Devuelve (mensajes, error): la lista de pares (código, texto) en orden de
    llegada y el texto del RuntimeError si lo hubo, o None. Nunca lanza.
    """
    raise NotImplementedError("Tarea 1: implementa capture")


def parse_message(text: str) -> dict:
    """Convierte un mensaje de clingo en un diccionario con las claves
    file, line, column, end_line, end_column, level, summary y detail."""
    raise NotImplementedError("Tarea 2: implementa parse_message")


def diagnose(program: str) -> dict:
    """Devuelve {"stage": "ok" | "parse" | "ground", "errors": [...], "warnings": [...]}.

    Cada error o aviso es el diccionario de parse_message más la clave
    "code" con el nombre del MessageCode.
    """
    raise NotImplementedError("Tarea 3: implementa diagnose")


def strict_ground(program: str, allowed: Iterable[MessageCode] = ()) -> clingo.Control:
    """Hace el grounding tratando como fallo cualquier aviso no permitido.

    Devuelve el Control ya instanciado o lanza ProgramWarnings con los
    mensajes no permitidos. Los errores de clingo se propagan tal cual.
    """
    raise NotImplementedError("Tarea 4: implementa strict_ground")


def limited(program: str, limit: int) -> tuple[list[str], Optional[str]]:
    """Como capture, pero con message_limit=`limit`.

    Devuelve los nombres de los códigos recibidos y el texto del error, o None.
    """
    raise NotImplementedError("Tarea 5: implementa limited")
