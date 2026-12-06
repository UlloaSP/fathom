"""Plugin de pytest de fathom.

1. Resumen por tareas al final de cada ejecución: cada test lleva
   ``@pytest.mark.task(taskno=N)`` y aquí se agrupan los resultados para que
   veas qué parte de ``instructions.md`` ya funciona, como en Exercism.
2. Si existe la variable de entorno ``FATHOM_JSON_REPORT``, escribe en esa ruta
   un informe JSON con cada test. Lo usa el editor web (``fathom.py serve``).
"""
import json
import os
from collections import defaultdict

import pytest

_results = defaultdict(lambda: {"passed": 0, "failed": 0})
_task_of = {}
_json_path = os.environ.get("FATHOM_JSON_REPORT")
_records = {}
_collection_errors = []


def pytest_collection_modifyitems(items):
    for item in items:
        marker = item.get_closest_marker("task")
        _task_of[item.nodeid] = marker.kwargs.get("taskno", 0) if marker else 0


def _crash_message(report):
    crash = getattr(report.longrepr, "reprcrash", None)
    if crash is not None:
        return crash.message
    return str(report.longrepr).strip().splitlines()[-1] if report.longrepr else ""


def _record(report, outcome):
    if not _json_path:
        return
    rec = _records.setdefault(report.nodeid, {
        "name": report.nodeid.split("::")[-1],
        "task": _task_of.get(report.nodeid, 0),
        "outcome": "passed",
        "message": "",
        "details": "",
        "stdout": "",
        "duration": 0.0,
    })
    rec["duration"] += getattr(report, "duration", 0.0)
    if outcome != "passed":
        rec["outcome"] = outcome
        rec["message"] = _crash_message(report)
        rec["details"] = report.longreprtext
    out = getattr(report, "capstdout", "")
    if out:
        rec["stdout"] = out


def pytest_runtest_logreport(report):
    task = _task_of.get(report.nodeid)
    if task is None:
        return
    if report.when == "call":
        _results[task]["passed" if report.passed else "failed"] += 1
        _record(report, "passed" if report.passed else ("skipped" if report.skipped else "failed"))
    elif report.failed:
        if report.when == "setup":
            _results[task]["failed"] += 1
        _record(report, "error")
    elif report.when == "setup" and report.skipped:
        _record(report, "skipped")


def pytest_collectreport(report):
    if _json_path and report.failed:
        _collection_errors.append({"where": report.nodeid, "details": report.longreprtext})


def pytest_sessionfinish(session, exitstatus):
    if not _json_path:
        return
    data = {
        "exitstatus": int(exitstatus),
        "tests": list(_records.values()),
        "collectionErrors": _collection_errors,
    }
    with open(_json_path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False)


def pytest_terminal_summary(terminalreporter):
    if not _results:
        return
    tr = terminalreporter
    tr.write_sep("─", "tareas")
    for task in sorted(_results):
        r = _results[task]
        total = r["passed"] + r["failed"]
        label = f"Tarea {task}" if task else "Sin tarea"
        mark = "✓" if r["failed"] == 0 else "✗"
        tr.write_line(f"  {mark} {label}: {r['passed']}/{total} tests")
