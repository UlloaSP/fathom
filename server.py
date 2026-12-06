#!/usr/bin/env python3
"""Servidor local de fathom: la API de la web y el ejecutor de tests.

    npm start                 compila la web con Vite y arranca este servidor
    npm run dev               este servidor en modo --dev, más Vite con recarga en caliente
    python fathom.py serve    solo el servidor (sirve dist/, que crea `npm run build`)

API (todas las llamadas llevan la cabecera X-Fathom-Token):

    GET  /api/tracks                                    los tracks y tu progreso en cada uno
    GET  /api/tracks/<track>                            un track entero, renderizado
    GET  /api/tracks/<track>/exercises/<ej>             tu código y los tests de un ejercicio
    POST /api/tracks/<track>/exercises/<ej>/save        guarda tu código
    POST /api/tracks/<track>/exercises/<ej>/run         lo guarda y ejecuta los tests
    POST /api/tracks/<track>/exercises/<ej>/reset       vuelve a la plantilla

Guarda lo que escribes en el editor en tracks/<track>/exercises/<ej>/<modulo>.py
(el mismo fichero que editarías a mano) y ejecuta pytest con tu Python.

Seguridad: el servidor ejecuta código, así que solo escucha en 127.0.0.1,
rechaza peticiones cuyo Host no sea el suyo (protección contra DNS rebinding)
y exige en cada llamada a la API un token aleatorio que solo conoce la página
que él mismo sirve (o Vite en desarrollo, que lo lee de .fathom-token). Otra
web abierta en tu navegador no puede leer ese token.
"""
from __future__ import annotations

import argparse
import ast
import atexit
import gzip
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import textwrap
import threading
import webbrowser
from datetime import date
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import catalog
import fathom as F

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
TOKEN_FILE = ROOT / ".fathom-token"
TEST_TIMEOUT = 90          # segundos; corta bucles infinitos en tu código
MAX_BODY = 2_000_000       # bytes
LOCAL_HOSTNAMES = {"127.0.0.1", "localhost"}
CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png",
    ".woff2": "font/woff2", ".json": "application/json; charset=utf-8", ".txt": "text/plain; charset=utf-8",
}
CONFIG_PLACEHOLDER = 'id="fathom-server">null<'


class State:
    def __init__(self, port: int):
        self.port = port
        self.token = secrets.token_urlsafe(32)
        self.allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        self.tracks = F.load_tracks()
        self._data: dict[str, dict] = {}
        self._data_lock = threading.Lock()
        self._run_locks: dict[str, threading.Lock] = {}
        self._locks_lock = threading.Lock()
        # Un solo escritor a la vez de .progress.json, aunque corran tests de varios ejercicios.
        self.progress_lock = threading.Lock()

    def client_config(self) -> dict:
        return {"token": self.token, "timeout": TEST_TIMEOUT}

    def page(self) -> bytes | None:
        index = DIST / "index.html"
        if not index.exists():
            return None
        html = index.read_text(encoding="utf-8")
        cfg = json.dumps(self.client_config())
        return html.replace(CONFIG_PLACEHOLDER, f'id="fathom-server">{cfg}<').encode("utf-8")

    def summaries(self) -> list[dict]:
        progress = F.load_progress()
        return [catalog.track_summary(t, F.completed_in(progress, tid)) for tid, t in self.tracks.items()]

    def data(self, track_id: str) -> dict:
        """Un track renderizado (en caché) con el progreso actual encima."""
        track = self.tracks[track_id]
        with self._data_lock:
            if track_id not in self._data:
                self._data[track_id] = catalog.track_data(track)
            static = self._data[track_id]
        return catalog.with_progress(static, track, F.completed_in(F.load_progress(), track_id))

    def run_lock(self, key: str) -> threading.Lock:
        with self._locks_lock:
            return self._run_locks.setdefault(key, threading.Lock())


# --------------------------------------------------------------------------
# Ejercicios
# --------------------------------------------------------------------------

def exercise_paths(track: dict, slug: str, meta: dict) -> dict:
    folder = F.exercise_dir(track, slug)
    return {
        "folder": folder,
        "solution": folder / f"{meta['module']}.py",
        "tests": folder / f"{meta['module']}_test.py",
        "stub": folder / ".meta" / "stub.py",
        "instructions": folder / ".docs" / "instructions.md",
    }


def test_sources(test_file: Path) -> dict[str, str]:
    """Código fuente de cada función de test, ya resaltado, por nombre."""
    src = test_file.read_text(encoding="utf-8")
    out = {}
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
            segment = ast.get_source_segment(src, node) or ""
            out[node.name] = catalog.code_block(textwrap.dedent(segment), "python")
    return out


def task_titles(instructions: Path) -> dict[int, str]:
    text = instructions.read_text(encoding="utf-8") if instructions.exists() else ""
    return {int(n): title.strip() for n, title in re.findall(r"^##\s+(\d+)\.\s*(.+)$", text, re.M)}


def exercise_payload(track: dict, slug: str, meta: dict) -> dict:
    p = exercise_paths(track, slug, meta)
    completed = F.completed_in(F.load_progress(), track["id"])
    return {
        "track": track["id"],
        "slug": slug,
        "module": meta["module"],
        "path": f"tracks/{track['id']}/exercises/{slug}/{meta['module']}.py",
        "code": p["solution"].read_text(encoding="utf-8") if p["solution"].exists() else "",
        "tests": test_sources(p["tests"]),
        "tasks": task_titles(p["instructions"]),
        "completed": slug in completed,
    }


def save_code(path: Path, code: str) -> None:
    path.write_text(code, encoding="utf-8", newline="\n")


def run_tests(track: dict, slug: str, meta: dict) -> dict:
    p = exercise_paths(track, slug, meta)
    fd, report_path = tempfile.mkstemp(prefix="fathom-report-", suffix=".json")
    os.close(fd)
    env = {**os.environ, "FATHOM_JSON_REPORT": report_path, "PYTHONIOENCODING": "utf-8",
           "PYTHONDONTWRITEBYTECODE": "1"}
    cmd = [sys.executable, "-m", "pytest", str(p["folder"]), "-q", "--tb=short", "-p", "no:cacheprovider"]
    try:
        proc = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=TEST_TIMEOUT)
    except subprocess.TimeoutExpired:
        os.unlink(report_path)
        return {"timeout": True, "tests": [], "collectionErrors": [], "exitstatus": None}
    try:
        with open(report_path, encoding="utf-8") as fh:
            report = json.load(fh)
    except (OSError, json.JSONDecodeError):
        # pytest murió antes de escribir el informe (p. ej. un segfault de clingo).
        report = {"exitstatus": proc.returncode, "tests": [], "collectionErrors": [],
                  "crashed": True, "output": (proc.stdout + proc.stderr)[-6000:]}
    finally:
        if os.path.exists(report_path):
            os.unlink(report_path)
    report["timeout"] = False
    return report


# --------------------------------------------------------------------------
# HTTP
# --------------------------------------------------------------------------

EXERCISE_PATH = re.compile(r"/api/tracks/([\w-]+)/exercises/([\w-]+)")


def make_handler(state: State, dev: bool):

    class Handler(BaseHTTPRequestHandler):
        server_version = "fathom"

        def log_message(self, fmt, *args):  # silencio salvo errores
            if len(args) > 1 and str(args[1]).startswith(("4", "5")):
                sys.stderr.write("  %s %s\n" % (self.command, fmt % args))

        # ---- utilidades ----
        def send(self, status: int, body: bytes, ctype: str) -> None:
            compress = (len(body) > 8192 and "gzip" in self.headers.get("Accept-Encoding", "")
                        and not ctype.startswith(("image/png", "font/")))
            if compress:
                body = gzip.compress(body, compresslevel=6)
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            if compress:
                self.send_header("Content-Encoding", "gzip")
                self.send_header("Vary", "Accept-Encoding")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(body)

        def json(self, status: int, data) -> None:
            self.send(status, json.dumps(data, ensure_ascii=False).encode("utf-8"),
                      "application/json; charset=utf-8")

        def error(self, status: int, message: str) -> None:
            self.json(status, {"error": message})

        def host_ok(self) -> bool:
            return self.headers.get("Host", "") in state.allowed_hosts

        def api_ok(self) -> bool:
            if not secrets.compare_digest(self.headers.get("X-Fathom-Token", ""), state.token):
                self.error(HTTPStatus.FORBIDDEN, "Falta el token de la página. Recarga la web.")
                return False
            origin = self.headers.get("Origin")
            # Solo páginas servidas desde esta máquina: este servidor o Vite en desarrollo.
            if origin and urlparse(origin).hostname not in LOCAL_HOSTNAMES:
                self.error(HTTPStatus.FORBIDDEN, "Origen no permitido.")
                return False
            return True

        def body(self) -> dict:
            length = int(self.headers.get("Content-Length") or 0)
            if length > MAX_BODY:
                raise ValueError("El código enviado es demasiado grande.")
            raw = self.rfile.read(length) if length else b"{}"
            return json.loads(raw.decode("utf-8") or "{}")

        def track(self, track_id: str):
            track = state.tracks.get(track_id)
            if track is None:
                self.error(HTTPStatus.NOT_FOUND, f"No existe el track «{track_id}».")
            return track

        def exercise(self, track_id: str, slug: str):
            track = self.track(track_id)
            if track is None:
                return None, None
            meta = track["exercises"].get(slug)
            if meta is None or meta.get("missing"):
                self.error(HTTPStatus.NOT_FOUND, f"El track «{track_id}» no tiene el ejercicio «{slug}».")
                return None, None
            return track, meta

        def static(self, path: str) -> None:
            target = (DIST / path.lstrip("/")).resolve()
            if (target.is_file() and target.is_relative_to(DIST.resolve())
                    and target.suffix in CONTENT_TYPES and target.name != "index.html"):
                return self.send(HTTPStatus.OK, target.read_bytes(), CONTENT_TYPES[target.suffix])
            return self.error(HTTPStatus.NOT_FOUND, "No encontrado.")

        # ---- rutas ----
        def do_GET(self):
            if not self.host_ok():
                return self.error(HTTPStatus.FORBIDDEN, "Host no permitido.")
            path = urlparse(self.path).path
            if path.startswith("/api/"):
                if not self.api_ok():
                    return None
                if path == "/api/tracks":
                    return self.json(HTTPStatus.OK, {"tracks": state.summaries()})
                m = re.fullmatch(r"/api/tracks/([\w-]+)", path)
                if m:
                    if self.track(m.group(1)) is not None:
                        return self.json(HTTPStatus.OK, state.data(m.group(1)))
                    return None
                m = EXERCISE_PATH.fullmatch(path)
                if m:
                    track, meta = self.exercise(*m.groups())
                    if meta:
                        return self.json(HTTPStatus.OK, exercise_payload(track, m.group(2), meta))
                    return None
                return self.error(HTTPStatus.NOT_FOUND, "No encontrado.")
            if path in ("/", "/index.html"):
                page = state.page()
                if page is None:
                    hint = ("En modo --dev la web la sirve Vite: abre la URL que imprime `npm run dev`."
                            if dev else "Falta compilar la web: ejecuta `npm run build`, o directamente `npm start`.")
                    return self.send(HTTPStatus.SERVICE_UNAVAILABLE, hint.encode("utf-8"),
                                     "text/plain; charset=utf-8")
                return self.send(HTTPStatus.OK, page, "text/html; charset=utf-8")
            return self.static(path)

        def do_POST(self):
            if not self.host_ok():
                return self.error(HTTPStatus.FORBIDDEN, "Host no permitido.")
            if not self.api_ok():
                return None
            m = re.fullmatch(EXERCISE_PATH.pattern + r"/(save|run|reset)", urlparse(self.path).path)
            if not m:
                return self.error(HTTPStatus.NOT_FOUND, "No encontrado.")
            track_id, slug, action = m.groups()
            track, meta = self.exercise(track_id, slug)
            if meta is None:
                return None
            p = exercise_paths(track, slug, meta)
            try:
                data = self.body()
            except (ValueError, json.JSONDecodeError) as exc:
                return self.error(HTTPStatus.BAD_REQUEST, str(exc))

            if action == "save":
                save_code(p["solution"], str(data.get("code", "")))
                return self.json(HTTPStatus.OK, {"saved": True})

            if action == "reset":
                if p["solution"].exists():
                    shutil.copy(p["solution"], p["solution"].with_suffix(".py.bak"))
                shutil.copy(p["stub"], p["solution"])
                return self.json(HTTPStatus.OK, {"code": p["solution"].read_text(encoding="utf-8")})

            # run
            if track["runner"] != "pytest":
                return self.error(HTTPStatus.NOT_IMPLEMENTED,
                                  f"Este track usa el ejecutor «{track['runner']}», que fathom todavía no sabe usar.")
            lock = state.run_lock(f"{track_id}/{slug}")
            if not lock.acquire(blocking=False):
                return self.error(HTTPStatus.CONFLICT, "Ya se están ejecutando los tests de este ejercicio.")
            try:
                if "code" in data:
                    save_code(p["solution"], str(data["code"]))
                report = run_tests(track, slug, meta)
                tests = report.get("tests", [])
                passed = (report.get("exitstatus") == 0 and tests
                          and all(t["outcome"] == "passed" for t in tests))
                with state.progress_lock:
                    progress = F.load_progress()
                    completed = F.completed_in(progress, track_id)
                    newly = bool(passed) and slug not in completed
                    if newly:
                        completed[slug] = date.today().isoformat()
                        F.save_progress(progress)
                report["passed"] = bool(passed)
                report["newlyCompleted"] = newly
                report["completed"] = slug in completed
                if newly:
                    report["progressPayload"] = catalog.progress_payload(track, completed)
                return self.json(HTTPStatus.OK, report)
            finally:
                lock.release()

    return Handler


def free_port(start: int) -> int:
    for port in range(start, start + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise SystemExit("No encuentro un puerto libre.")


def write_token_file(state: State) -> None:
    TOKEN_FILE.write_text(json.dumps({"port": state.port, **state.client_config()}), encoding="utf-8")

    def cleanup() -> None:
        try:
            if json.loads(TOKEN_FILE.read_text(encoding="utf-8")).get("token") == state.token:
                TOKEN_FILE.unlink()
        except (OSError, ValueError):
            pass

    atexit.register(cleanup)


def serve(port: int = 4818, open_browser: bool = True, dev: bool = False) -> None:
    if not dev and not (DIST / "index.html").exists():
        raise SystemExit("\n  Falta compilar la web. Ejecuta `npm install` y después `npm start`\n"
                         "  (o `npm run build` y vuelve a lanzar este comando).\n")
    port = free_port(port)
    state = State(port)
    if not state.tracks:
        raise SystemExit("\n  No hay ningún track: falta tracks/<track>/track.json.\n")
    for track_id in state.tracks:
        state.data(track_id)  # calienta la caché antes de recibir la primera visita
    httpd = ThreadingHTTPServer(("127.0.0.1", port), make_handler(state, dev))
    write_token_file(state)
    url = f"http://127.0.0.1:{port}/"
    if dev:
        print(f"\n  API de fathom en {url} (modo desarrollo: la web la sirve Vite)", flush=True)
    else:
        print(f"\n  fathom en {url}", flush=True)
        print("  Ctrl+C para parar.\n", flush=True)
        if open_browser:
            threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n  Servidor detenido.")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Servidor local de fathom")
    parser.add_argument("--port", type=int, default=4818)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--dev", action="store_true")
    args = parser.parse_args()
    os.chdir(ROOT)
    serve(args.port, not args.no_browser, args.dev)
