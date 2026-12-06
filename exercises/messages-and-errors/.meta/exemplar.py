"""Solución de referencia de messages-and-errors."""
from __future__ import annotations

import re
from typing import Iterable, Optional

import clingo
from clingo import MessageCode


class ProgramWarnings(Exception):
    """El programa produjo avisos que no estaban permitidos."""

    def __init__(self, messages: list[tuple[MessageCode, str]]):
        self.messages = messages
        self.codes = {code for code, _ in messages}
        super().__init__(f"{len(messages)} aviso(s) no permitidos: " + ", ".join(sorted(c.name for c in self.codes)))


def capture(program: str) -> tuple[list[tuple[MessageCode, str]], Optional[str]]:
    messages: list[tuple[MessageCode, str]] = []
    ctl = clingo.Control(logger=lambda code, msg: messages.append((code, msg)))
    try:
        ctl.add(program)
        ctl.ground()
    except RuntimeError as exc:
        return messages, str(exc)
    return messages, None


_HEADER = re.compile(
    r"^(?P<file>.*?)"
    r"(?::(?P<line>\d+):(?P<column>\d+)(?:-(?:(?P<end_line>\d+):)?(?P<end_column>\d+))?)?"
    r": (?P<level>info|warning|error|note): (?P<summary>.*)$"
)


def parse_message(text: str) -> dict:
    first, *rest = text.splitlines()
    m = _HEADER.match(first)
    if m is None:
        raise ValueError(f"mensaje con formato desconocido: {first!r}")

    def num(name: str) -> Optional[int]:
        value = m.group(name)
        return int(value) if value is not None else None

    line = num("line")
    column = num("column")
    end_column = num("end_column")
    end_line = num("end_line")
    if end_line is None and end_column is not None:
        end_line = line
    summary = m.group("summary").rstrip()
    if summary.endswith(":"):
        summary = summary[:-1]
    return {
        "file": m.group("file"),
        "line": line,
        "column": column,
        "end_line": end_line,
        "end_column": end_column,
        "level": m.group("level"),
        "summary": summary,
        "detail": "\n".join(r.strip() for r in rest if r.strip()),
    }


def diagnose(program: str) -> dict:
    messages: list[tuple[MessageCode, str]] = []
    ctl = clingo.Control(logger=lambda code, msg: messages.append((code, msg)))
    stage = "ok"
    try:
        stage = "parse"
        ctl.add(program)
        stage = "ground"
        ctl.ground()
        stage = "ok"
    except RuntimeError:
        pass
    errors, warnings = [], []
    for code, text in messages:
        entry = {"code": code.name, **parse_message(text)}
        (errors if code == MessageCode.RuntimeError else warnings).append(entry)
    return {"stage": stage, "errors": errors, "warnings": warnings}


def strict_ground(program: str, allowed: Iterable[MessageCode] = ()) -> clingo.Control:
    allowed = set(allowed)
    messages: list[tuple[MessageCode, str]] = []
    # El logger solo anota: lanzar una excepción desde él mata el proceso.
    ctl = clingo.Control(logger=lambda code, msg: messages.append((code, msg)))
    ctl.add(program)
    ctl.ground()
    bad = [(c, m) for c, m in messages if c != MessageCode.RuntimeError and c not in allowed]
    if bad:
        raise ProgramWarnings(bad)
    return ctl


def limited(program: str, limit: int) -> tuple[list[str], Optional[str]]:
    codes: list[str] = []
    ctl = clingo.Control(logger=lambda code, msg: codes.append(code.name), message_limit=limit)
    try:
        ctl.add(program)
        ctl.ground()
    except RuntimeError as exc:
        return codes, str(exc)
    return codes, None
