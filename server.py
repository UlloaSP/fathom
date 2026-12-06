#!/usr/bin/env python3
"""Servidor local del track: la API de la web y el ejecutor de tests.

    npm start                 compila la web con Vite y arranca este servidor
    npm run dev               este servidor en modo --dev, más Vite con recarga en caliente
    python track.py serve     solo el servidor (sirve dist/, que crea `npm run build`)

Guarda lo que escribes en el editor en exercises/<ejercicio>/<modulo>.py (el
mismo fichero que editarías a mano) y ejecuta pytest con tu clingo instalado.

Seguridad: el servidor ejecuta código, así que solo escucha en 127.0.0.1,
rechaza peticiones cuyo Host no sea el suyo (protección contra DNS rebinding)
y exige en cada llamada a la API un token aleatorio que solo conoce la página
que él mismo sirve (o Vite en desarrollo, que lo lee de .track-token). Otra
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

import track as T
import track_data

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
TOKEN_FILE = ROOT / ".track-token"
TEST_TIMEOUT = 90          # segundos; corta bucles infinitos en tu código
MAX_BODY = 2_000_000       # bytes
LOCAL_HOSTNAMES = {"127.0.0.1", "localhost"}
CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png",
    ".woff2": "font/woff2", ".json": "application/json; charset=utf-8", ".txt": "text/plain; charset=utf-8",
}
CONFIG_PLACEHOLDER = 'id="track-server">null<'


class State:
    def __init__(self, port: int):
        self.port = port
        self.token = secrets.token_urlsafe(32)
        self.allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        self.track = T.load_track()
        self._data: dict | None = None
        self._data_lock = threading.Lock()
        self._run_locks: dict[str, threading.Lock] = {}
        self._locks_lock = threading.Lock()

    def client_config(self) -> dict:
        return {"token": self.token, "timeout": TEST_TIMEOUT}

    def page(self) -> bytes | None:
        index = DIST / "index.html"
        if not index.exists():
            return None
        html = index.read_text(encoding="utf-8")
        cfg = json.dumps(self.client_config())
        return html.replace(CONFIG_PLACEHOLDER, f'id="track-server">{cfg}<').encode("utf-8")

    def data(self) -> dict:
        """Ejercicios renderizados (en caché) con el progreso actual encima."""
        with self._data_lock:
            if self._data is None:
                self._data = track_data.track_data()
            static = self._data
        return track_data.with_progress(static, self.track, T.load_progress())

    def run_lock(self, slug: str) -> threading.Lock:
        with self._locks_lock:
            return self._run_locks.setdefault(slug, threading.Lock())


# --------------------------------------------------------------------------
# Ejercicios
# --------------------------------------------------------------------------

def exercise_paths(slug: str, meta: dict) -> dict:
    folder = T.EXERCISES / slug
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
            out[node.name] = track_data.code_block(textwrap.dedent(segment), "python")
    return out


def task_titles(instructions: Path) -> dict[int, str]:
    text = instructions.read_text(encoding="utf-8") if instructions.exists() else ""
    return {int(n): title.strip() for n, title in re.findall(r"^##\s+(\d+)\.\s*(.+)$", text, re.M)}


def exercise_payload(slug: str, meta: dict) -> dict:
    p = exercise_paths(slug, meta)
    progress = T.load_progress()
    return {
        "slug": slug,
        "module": meta["module"],
        "path": f"exercises/{slug}/{meta['module']}.py",
        "code": p["solution"].read_text(encoding="utf-8") if p["solution"].exists() else "",
        "tests": test_sources(p["tests"]),
        "tasks": task_titles(p["instructions"]),
        "completed": slug in progress["completed"],
    }


def save_code(path: Path, code: str) -> None:
    path.write_text(code, encoding="utf-8", newline="\n")


def run_tests(slug: str, meta: dict) -> dict:
    p = exercise_paths(slug, meta)
    fd, report_path = tempfile.mkstemp(prefix="track-report-", suffix=".json")
    os.close(fd)
    env = {**os.environ, "TRACK_JSON_REPORT": report_path, "PYTHONIOENCODING": "utf-8",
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

def make_handler(state: State, dev: bool):
    track = state.track

    class Handler(BaseHTTPRequestHandler):
        server_version = "clingo-track"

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
            if not secrets.compare_digest(self.headers.get("X-Track-Token", ""), state.token):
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

        def exercise(self, slug: str):
            meta = track["exercises"].get(slug)
            if meta is None or meta.get("missing"):
                self.error(HTTPStatus.NOT_FOUND, f"No existe el ejercicio «{slug}».")
                return None
            return meta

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
                if path == "/api/track":
                    return self.json(HTTPStatus.OK, state.data())
                m = re.fullmatch(r"/api/exercises/([\w-]+)", path)
                if m:
                    meta = self.exercise(m.group(1))
                    if meta:
                        return self.json(HTTPStatus.OK, exercise_payload(m.group(1), meta))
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
            m = re.fullmatch(r"/api/exercises/([\w-]+)/(save|run|reset)", urlparse(self.path).path)
            if not m:
                return self.error(HTTPStatus.NOT_FOUND, "No encontrado.")
            slug, action = m.groups()
            meta = self.exercise(slug)
            if meta is None:
                return None
            p = exercise_paths(slug, meta)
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
            lock = state.run_lock(slug)
            if not lock.acquire(blocking=False):
                return self.error(HTTPStatus.CONFLICT, "Ya se están ejecutando los tests de este ejercicio.")
            try:
                if "code" in data:
                    save_code(p["solution"], str(data["code"]))
                report = run_tests(slug, meta)
                tests = report.get("tests", [])
                passed = (report.get("exitstatus") == 0 and tests
                          and all(t["outcome"] == "passed" for t in tests))
                progress = T.load_progress()
                newly = bool(passed) and slug not in progress["completed"]
                if newly:
                    progress["completed"][slug] = date.today().isoformat()
                    T.save_progress(progress)
                report["passed"] = bool(passed)
                report["newlyCompleted"] = newly
                report["completed"] = slug in progress["completed"]
                if newly:
                    report["progressPayload"] = track_data.progress_payload(track, progress)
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
    state.data()  # calienta la caché antes de recibir la primera visita
    httpd = ThreadingHTTPServer(("127.0.0.1", port), make_handler(state, dev))
    write_token_file(state)
    url = f"http://127.0.0.1:{port}/"
    if dev:
        print(f"\n  API del track en {url} (modo desarrollo: la web la sirve Vite)", flush=True)
    else:
        print(f"\n  Track de clingo en {url}", flush=True)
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
    parser = argparse.ArgumentParser(description="Servidor local del track de clingo")
    parser.add_argument("--port", type=int, default=4818)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--dev", action="store_true")
    args = parser.parse_args()
    os.chdir(ROOT)
    serve(args.port, not args.no_browser, args.dev)
