#!/usr/bin/env python3
"""Herramienta de línea de comandos del track de clingo.

Uso:
    python track.py serve           arranca el servidor de la web (mejor: npm start)
    python track.py                 muestra el mapa del track y tu progreso
    python track.py next            dice qué ejercicio toca ahora
    python track.py show SLUG       imprime las instrucciones de un ejercicio
    python track.py test SLUG       ejecuta los tests de tu solución
    python track.py hint SLUG       imprime las pistas
    python track.py solution SLUG   muestra la solución de referencia
    python track.py reset SLUG      devuelve tu solución a la plantilla inicial
    python track.py verify [SLUG]   (mantenimiento) comprueba que la solución
                                    de referencia pasa y la plantilla falla
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXERCISES = ROOT / "exercises"
PROGRESS = ROOT / ".progress.json"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


# --------------------------------------------------------------------------
# Datos del track
# --------------------------------------------------------------------------

def load_track() -> dict:
    """Une config.json con el .meta/config.json de cada ejercicio."""
    track = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    exercises = {}
    for level_no, level in enumerate(track["levels"], start=1):
        level["number"] = level_no
        for slug in level["exercises"]:
            meta_path = EXERCISES / slug / ".meta" / "config.json"
            if meta_path.exists():
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
            else:
                meta = {"title": slug, "module": slug.replace("-", "_"), "missing": True}
            meta.setdefault("prerequisites", [])
            meta.setdefault("concepts", [])
            meta["slug"] = slug
            meta["level"] = level_no
            exercises[slug] = meta
    track["exercises"] = exercises
    return track


def load_progress() -> dict:
    if PROGRESS.exists():
        return json.loads(PROGRESS.read_text(encoding="utf-8"))
    return {"completed": {}}


def save_progress(progress: dict) -> None:
    PROGRESS.write_text(json.dumps(progress, indent=2, ensure_ascii=False), encoding="utf-8")


def status_of(slug: str, track: dict, progress: dict) -> str:
    if slug in progress["completed"]:
        return "completado"
    prereqs = track["exercises"][slug]["prerequisites"]
    if all(p in progress["completed"] for p in prereqs):
        return "disponible"
    return "bloqueado"


def ordered_slugs(track: dict) -> list[str]:
    return [s for level in track["levels"] for s in level["exercises"]]


def require_slug(slug: str, track: dict) -> dict:
    if slug not in track["exercises"]:
        known = ", ".join(ordered_slugs(track))
        sys.exit(f"No existe el ejercicio «{slug}». Ejercicios: {known}")
    return track["exercises"][slug]


# --------------------------------------------------------------------------
# Comandos
# --------------------------------------------------------------------------

MARKS = {"completado": "●", "disponible": "○", "bloqueado": "·"}


def cmd_map(_args) -> None:
    track = load_track()
    progress = load_progress()
    done = len(progress["completed"])
    total = len(track["exercises"])
    print(f"\n  {track['name']} — {track['subtitle']}")
    print(f"  {done} de {total} ejercicios completados\n")
    for level in track["levels"]:
        print(f"  Nivel {level['number']}. {level['title']}")
        for slug in level["exercises"]:
            meta = track["exercises"][slug]
            st = status_of(slug, track, progress)
            print(f"     {MARKS[st]} {slug:<24} {meta['title']}")
        print()
    print("  ● completado   ○ disponible   · le faltan requisitos")
    print("  Siguiente paso: python track.py next")
    print("  Editor en el navegador: npm start\n")


def cmd_next(_args) -> None:
    track = load_track()
    progress = load_progress()
    for slug in ordered_slugs(track):
        if status_of(slug, track, progress) == "disponible":
            meta = track["exercises"][slug]
            folder = EXERCISES / slug
            print(f"\n  Toca: {slug} — {meta['title']}")
            print(f"  {meta.get('blurb', '')}\n")
            print(f"  1. Lee      {folder / '.docs' / 'introduction.md'}")
            print(f"  2. Resuelve {folder / (meta['module'] + '.py')}")
            print(f"  3. Prueba   python track.py test {slug}\n")
            return
    print("\n  Has completado el track entero.\n")


def cmd_show(args) -> None:
    track = load_track()
    require_slug(args.slug, track)
    print((EXERCISES / args.slug / ".docs" / "instructions.md").read_text(encoding="utf-8"))


def cmd_hint(args) -> None:
    track = load_track()
    require_slug(args.slug, track)
    print((EXERCISES / args.slug / ".docs" / "hints.md").read_text(encoding="utf-8"))


UTF8_ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}


def run_pytest(folder: Path, cwd: Path) -> int:
    cmd = [sys.executable, "-m", "pytest", str(folder), "-q", "--tb=short", "-p", "no:cacheprovider"]
    return subprocess.call(cmd, cwd=cwd, env=UTF8_ENV)


def cmd_test(args) -> None:
    track = load_track()
    meta = require_slug(args.slug, track)
    progress = load_progress()
    st = status_of(args.slug, track, progress)
    if st == "bloqueado":
        missing = [p for p in meta["prerequisites"] if p not in progress["completed"]]
        print(f"  Aviso: te faltan requisitos ({', '.join(missing)}). Los tests se ejecutan igual.\n")
    code = run_pytest(EXERCISES / args.slug, ROOT)
    if code == 0:
        first = args.slug not in progress["completed"]
        progress["completed"].setdefault(args.slug, date.today().isoformat())
        save_progress(progress)
        if first:
            print(f"\n  {args.slug} completado. Ya puedes ver la solución de referencia:")
            print(f"  python track.py solution {args.slug}")
        cmd_next(args)
    sys.exit(code)


def cmd_solution(args) -> None:
    track = load_track()
    require_slug(args.slug, track)
    progress = load_progress()
    if args.slug not in progress["completed"] and not args.force:
        sys.exit(
            "  Todavía no has completado este ejercicio. Si de verdad quieres verla,\n"
            f"  usa: python track.py solution {args.slug} --force"
        )
    print((EXERCISES / args.slug / ".meta" / "exemplar.py").read_text(encoding="utf-8"))


def cmd_reset(args) -> None:
    track = load_track()
    meta = require_slug(args.slug, track)
    folder = EXERCISES / args.slug
    target = folder / f"{meta['module']}.py"
    backup = folder / f"{meta['module']}.py.bak"
    if target.exists():
        shutil.copy(target, backup)
    shutil.copy(folder / ".meta" / "stub.py", target)
    print(f"  {target.name} vuelve a ser la plantilla. Tu versión anterior está en {backup.name}.")


def cmd_serve(args) -> None:
    import server
    server.serve(args.port, not args.no_browser, args.dev)


def verify_one(slug: str, meta: dict) -> tuple[bool, str]:
    src = EXERCISES / slug
    module = meta["module"]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for name in ("pytest.ini", "conftest.py"):
            shutil.copy(ROOT / name, tmp / name)
        dest = tmp / slug
        shutil.copytree(src, dest, ignore=shutil.ignore_patterns("__pycache__"))
        # 1. La plantilla debe fallar.
        stub_code = subprocess.call(
            [sys.executable, "-m", "pytest", str(dest), "-q", "-x", "-p", "no:cacheprovider"],
            cwd=tmp, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        # 2. La solución de referencia debe pasar.
        shutil.copy(dest / ".meta" / "exemplar.py", dest / f"{module}.py")
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", str(dest), "-q", "--tb=short", "-p", "no:cacheprovider"],
            cwd=tmp, env=UTF8_ENV, capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
    problems = []
    if stub_code == 0:
        problems.append("la plantilla pasa los tests")
    if proc.returncode != 0:
        problems.append("la solución de referencia falla:\n" + proc.stdout[-3000:] + proc.stderr[-1500:])
    for f in (".docs/introduction.md", ".docs/instructions.md", ".docs/hints.md"):
        if not (src / f).exists():
            problems.append(f"falta {f}")
    return (not problems, "; ".join(problems))


def cmd_verify(args) -> None:
    track = load_track()
    slugs = [args.slug] if args.slug else ordered_slugs(track)
    failures = 0
    for slug in slugs:
        meta = require_slug(slug, track)
        if meta.get("missing"):
            print(f"  ? {slug}: todavía no existe")
            failures += 1
            continue
        ok, msg = verify_one(slug, meta)
        print(f"  {'✓' if ok else '✗'} {slug}" + ("" if ok else f": {msg}"))
        failures += not ok
    sys.exit(1 if failures else 0)


def main() -> None:
    parser = argparse.ArgumentParser(prog="track.py", description="Track de la API de clingo")
    sub = parser.add_subparsers(dest="cmd")
    sub.add_parser("map")
    sub.add_parser("next")
    for name in ("show", "hint", "test", "reset"):
        p = sub.add_parser(name)
        p.add_argument("slug")
    p = sub.add_parser("solution")
    p.add_argument("slug")
    p.add_argument("--force", action="store_true")
    p = sub.add_parser("serve")
    p.add_argument("--port", type=int, default=4818)
    p.add_argument("--no-browser", action="store_true")
    p.add_argument("--dev", action="store_true", help="solo la API; la web la sirve Vite (npm run dev)")
    p = sub.add_parser("verify")
    p.add_argument("slug", nargs="?")
    args = parser.parse_args()
    handlers = {
        None: cmd_map, "map": cmd_map, "next": cmd_next, "show": cmd_show,
        "hint": cmd_hint, "test": cmd_test, "solution": cmd_solution,
        "verify": cmd_verify, "reset": cmd_reset, "serve": cmd_serve,
    }
    os.chdir(ROOT)
    handlers[args.cmd](args)


if __name__ == "__main__":
    main()
