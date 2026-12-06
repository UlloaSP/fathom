"""assumptions-and-cores: preguntar «¿y si…?» y explicar los «no».

Lee .docs/introduction.md y .docs/instructions.md antes de empezar.
Ejecuta los tests con:  python fathom.py test clingo/assumptions-and-cores
"""
from __future__ import annotations

from typing import Optional

import clingo


def check_with(program: str, true_atoms: list[str], false_atoms: list[str]) -> bool:
    """¿Tiene el programa un answer set con esos átomos verdaderos y esos falsos?

    Usa suposiciones de la forma (Symbol, bool).
    """
    raise NotImplementedError("Tarea 1: implementa check_with")


def models_under(program: str, literals: list[str]) -> list[list[str]]:
    """Todos los answer sets que cumplen los literales ("a", "not b"), ordenados.

    Usa suposiciones como literales de programa enteros.
    """
    raise NotImplementedError("Tarea 2: implementa models_under")


def explain(program: str, assumptions: list[str]) -> Optional[list[str]]:
    """El núcleo insatisfacible que da clingo, como literales ordenados ("a", "not d").

    Devuelve None si el programa es satisfacible con esas suposiciones.
    """
    raise NotImplementedError("Tarea 3: implementa explain")


def minimal_explanation(program: str, assumptions: list[str]) -> Optional[list[str]]:
    """Un núcleo mínimo: si quitas cualquiera de sus literales, deja de ser insatisfacible."""
    raise NotImplementedError("Tarea 4: implementa minimal_explanation")


def answer_queries(program: str, queries: list[list[str]]) -> list[bool]:
    """Responde muchas consultas de suposiciones con un único Control y un único grounding."""
    raise NotImplementedError("Tarea 5: implementa answer_queries")
