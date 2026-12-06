#!/usr/bin/env python3
"""fathom: ejercicios con tests para aprender a fondo, por tracks.

Cada track vive en tracks/<track>/: un track.json con sus niveles y una
carpeta exercises/ con un ejercicio por subcarpeta. Donde se pide un
EJERCICIO vale tanto `track/ejercicio` como solo `ejercicio`, si su nombre
no se repite en otro track.

Uso:
    python fathom.py                  tus tracks y el progreso en cada uno
    python fathom.py map [TRACK]      el mapa de un track
    python fathom.py next [TRACK]     qué ejercicio toca ahora
    python fathom.py show EJERCICIO   imprime las instrucciones
    python fathom.py test EJERCICIO   ejecuta los tests de tu solución
    python fathom.py hint EJERCICIO   imprime las pistas
    python fathom.py solution EJERCICIO   muestra la solución de referencia
    python fathom.py reset EJERCICIO  devuelve tu solución a la plantilla inicial
    python fathom.py serve            arranca el servidor de la web (mejor: npm start)
    python fathom.py verify [TRACK | EJERCICIO]
                                      (mantenimiento) comprueba que la solución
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
TRACKS = ROOT / "tracks"
PROGRESS = ROOT / ".progress.json"

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8")


# --------------------------------------------------------------------------
# Tracks
# --------------------------------------------------------------------------

def track_ids() -> list[str]:
    """Los tracks instalados, en el orden de su campo `order` (y después por nombre)."""
    found = []
    for folder in TRACKS.iterdir() if TRACKS.exists() else []:
        cfg = folder / "track.json"
        if folder.is_dir() and cfg.exists():
            order = json.loads(cfg.read_text(encoding="utf-8")).get("order", 1000)
            found.append((order, folder.name))
    return [name for _, name in sorted(found)]


def load_track(track_id: str) -> dict:
    """Une tracks/<id>/track.json con el .meta/config.json de cada ejercicio."""
    folder = TRACKS / track_id
    track = json.loads((folder / "track.json").read_text(encoding="utf-8"))
    track["id"] = track_id
    track["dir"] = folder
    track["exercises_dir"] = folder / "exercises"
    track.setdefault("runner", "pytest")
    exercises = {}
    for level_no, level in enumerate(track["levels"], start=1):
        level["number"] = level_no
        for slug in level["exercises"]:
            meta_path = track["exercises_dir"] / slug / ".meta" / "config.json"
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


def load_tracks() -> dict[str, dict]:
    return {tid: load_track(tid) for tid in track_ids()}


def require_track(track_id: str) -> dict:
    if track_id not in track_ids():
        sys.exit(f"No existe el track «{track_id}». Tracks: {', '.join(track_ids()) or 'ninguno'}")
    return load_track(track_id)


def default_track(track_id: str | None) -> dict:
    """El track pedido o, si no se pide ninguno y solo hay uno, ese."""
    if track_id:
        return require_track(track_id)
    ids = track_ids()
    if len(ids) == 1:
        return load_track(ids[0])
    sys.exit(f"Hay varios tracks; indica cuál: {', '.join(ids)}")


def resolve(spec: str) -> tuple[dict, dict]:
    """`track/ejercicio` o `ejercicio` → (track, meta del ejercicio)."""
    if "/" in spec:
        track_id, slug = spec.split("/", 1)
        track = require_track(track_id)
        if slug not in track["exercises"]:
            sys.exit(f"El track «{track_id}» no tiene el ejercicio «{slug}». "
                     f"Ejercicios: {', '.join(ordered_slugs(track))}")
        return track, track["exercises"][slug]
    owners = [t for t in load_tracks().values() if spec in t["exercises"]]
    if not owners:
        sys.exit(f"No existe el ejercicio «{spec}» en ningún track.")
    if len(owners) > 1:
        options = ", ".join(f"{t['id']}/{spec}" for t in owners)
        sys.exit(f"Hay un ejercicio «{spec}» en varios tracks; elige uno: {options}")
    return owners[0], owners[0]["exercises"][spec]


def exercise_dir(track: dict, slug: str) -> Path:
    return track["exercises_dir"] / slug


def ordered_slugs(track: dict) -> list[str]:
    return [s for level in track["levels"] for s in level["exercises"]]


# --------------------------------------------------------------------------
# Progreso: {"tracks": {"<track>": {"completed": {"<ejercicio>": "AAAA-MM-DD"}}}}
# --------------------------------------------------------------------------

def load_progress() -> dict:
    if not PROGRESS.exists():
        return {"tracks": {}}
    data = json.loads(PROGRESS.read_text(encoding="utf-8"))
    if "completed" in data and "tracks" not in data:
        # Formato antiguo, de cuando solo había un track: se reparte por dueño.
        legacy = data["completed"]
        data = {"tracks": {}}
        for track in load_tracks().values():
            mine = {s: d for s, d in legacy.items() if s in track["exercises"]}
            if mine:
                data["tracks"][track["id"]] = {"completed": mine}
        save_progress(data)
    data.setdefault("tracks", {})
    return data


def save_progress(progress: dict) -> None:
    PROGRESS.write_text(json.dumps(progress, indent=2, ensure_ascii=False), encoding="utf-8")


def completed_in(progress: dict, track_id: str) -> dict[str, str]:
    """Los completados de un track (el diccionario vivo: se puede modificar)."""
    return progress["tracks"].setdefault(track_id, {"completed": {}})["completed"]


def status_of(slug: str, track: dict, completed: dict) -> str:
    if slug in completed:
        return "completado"
    prereqs = track["exercises"][slug]["prerequisites"]
    if all(p in completed for p in prereqs):
        return "disponible"
    return "bloqueado"


# --------------------------------------------------------------------------
# Comandos
# --------------------------------------------------------------------------

MARKS = {"completado": "●", "disponible": "○", "bloqueado": "·"}


def print_map(track: dict, completed: dict) -> None:
    done = sum(1 for s in track["exercises"] if s in completed)
    print(f"\n  {track['name']} — {track['subtitle']}")
    print(f"  {done} de {len(track['exercises'])} ejercicios completados\n")
    for level in track["levels"]:
        print(f"  Nivel {level['number']}. {level['title']}")
        for slug in level["exercises"]:
            st = status_of(slug, track, completed)
            print(f"     {MARKS[st]} {slug:<24} {track['exercises'][slug]['title']}")
        print()
    print("  ● completado   ○ disponible   · le faltan requisitos")
    print(f"  Siguiente paso: python fathom.py next {track['id']}")
    print("  Editor en el navegador: npm start\n")


def cmd_map(args) -> None:
    progress = load_progress()
    ids = track_ids()
    if getattr(args, "track", None) or len(ids) == 1:
        track = default_track(getattr(args, "track", None))
        print_map(track, completed_in(progress, track["id"]))
        return
    print("\n  fathom — tus tracks\n")
    for tid in ids:
        track = load_track(tid)
        done = sum(1 for s in track["exercises"] if s in completed_in(progress, tid))
        print(f"  {tid:<16} {done:>3}/{len(track['exercises']):<3} {track['subtitle']}")
    print("\n  Mapa de un track: python fathom.py map <track>")
    print("  Editor en el navegador: npm start\n")


def cmd_next(args) -> None:
    progress = load_progress()
    tracks = [require_track(args.track)] if getattr(args, "track", None) else load_tracks().values()
    for track in tracks:
        completed = completed_in(progress, track["id"])
        for slug in ordered_slugs(track):
            if status_of(slug, track, completed) == "disponible":
                meta = track["exercises"][slug]
                folder = exercise_dir(track, slug)
                print(f"\n  Toca: {track['id']}/{slug} — {meta['title']}")
                print(f"  {meta.get('blurb', '')}\n")
                print(f"  1. Lee      {folder / '.docs' / 'introduction.md'}")
                print(f"  2. Resuelve {folder / (meta['module'] + '.py')}")
                print(f"  3. Prueba   python fathom.py test {track['id']}/{slug}\n")
                return
    print("\n  No queda nada pendiente: track completado.\n")


def cmd_show(args) -> None:
    track, meta = resolve(args.exercise)
    print((exercise_dir(track, meta["slug"]) / ".docs" / "instructions.md").read_text(encoding="utf-8"))


def cmd_hint(args) -> None:
    track, meta = resolve(args.exercise)
    print((exercise_dir(track, meta["slug"]) / ".docs" / "hints.md").read_text(encoding="utf-8"))


UTF8_ENV = {**os.environ, "PYTHONIOENCODING": "utf-8"}


def require_runner(track: dict) -> None:
    if track["runner"] != "pytest":
        sys.exit(f"El track «{track['id']}» usa el ejecutor «{track['runner']}», que fathom todavía no sabe usar.")


def cmd_test(args) -> None:
    track, meta = resolve(args.exercise)
    require_runner(track)
    slug = meta["slug"]
    progress = load_progress()
    completed = completed_in(progress, track["id"])
    if status_of(slug, track, completed) == "bloqueado":
        missing = [p for p in meta["prerequisites"] if p not in completed]
        print(f"  Aviso: te faltan requisitos ({', '.join(missing)}). Los tests se ejecutan igual.\n")
    cmd = [sys.executable, "-m", "pytest", str(exercise_dir(track, slug)), "-q", "--tb=short", "-p", "no:cacheprovider"]
    code = subprocess.call(cmd, cwd=ROOT, env=UTF8_ENV)
    if code == 0:
        first = slug not in completed
        completed.setdefault(slug, date.today().isoformat())
        save_progress(progress)
        if first:
            print(f"\n  {slug} completado. Ya puedes ver la solución de referencia:")
            print(f"  python fathom.py solution {track['id']}/{slug}")
        args.track = track["id"]
        cmd_next(args)
    sys.exit(code)


def cmd_solution(args) -> None:
    track, meta = resolve(args.exercise)
    slug = meta["slug"]
    if slug not in completed_in(load_progress(), track["id"]) and not args.force:
        sys.exit(
            "  Todavía no has completado este ejercicio. Si de verdad quieres verla,\n"
            f"  usa: python fathom.py solution {track['id']}/{slug} --force"
        )
    print((exercise_dir(track, slug) / ".meta" / "exemplar.py").read_text(encoding="utf-8"))


def cmd_reset(args) -> None:
    track, meta = resolve(args.exercise)
    folder = exercise_dir(track, meta["slug"])
    target = folder / f"{meta['module']}.py"
    backup = folder / f"{meta['module']}.py.bak"
    if target.exists():
        shutil.copy(target, backup)
    shutil.copy(folder / ".meta" / "stub.py", target)
    print(f"  {target.name} vuelve a ser la plantilla. Tu versión anterior está en {backup.name}.")


def cmd_serve(args) -> None:
    import server
    server.serve(args.port, not args.no_browser, args.dev)


def verify_one(track: dict, meta: dict) -> tuple[bool, str]:
    slug = meta["slug"]
    src = exercise_dir(track, slug)
    module = meta["module"]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for name in ("pytest.ini", "conftest.py"):
            shutil.copy(ROOT / name, tmp / name)
        dest = tmp / slug
        shutil.copytree(src, dest, ignore=shutil.ignore_patterns("__pycache__", "*.bak"))
        # 1. La plantilla debe fallar.
        shutil.copy(dest / ".meta" / "stub.py", dest / f"{module}.py")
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
    if not args.spec:
        targets = [(t, s) for t in load_tracks().values() for s in ordered_slugs(t)]
    elif "/" not in args.spec and args.spec in track_ids():
        track = load_track(args.spec)
        targets = [(track, s) for s in ordered_slugs(track)]
    else:
        track, meta = resolve(args.spec)
        targets = [(track, meta["slug"])]
    failures = 0
    for track, slug in targets:
        meta = track["exercises"][slug]
        name = f"{track['id']}/{slug}"
        if meta.get("missing"):
            print(f"  ? {name}: todavía no existe")
            failures += 1
            continue
        if track["runner"] != "pytest":
            print(f"  ? {name}: ejecutor «{track['runner']}» no soportado")
            failures += 1
            continue
        ok, msg = verify_one(track, meta)
        print(f"  {'✓' if ok else '✗'} {name}" + ("" if ok else f": {msg}"))
        failures += not ok
    print(f"\n  {len(targets) - failures} de {len(targets)} ejercicios correctos.")
    sys.exit(1 if failures else 0)


def main() -> None:
    parser = argparse.ArgumentParser(prog="fathom.py", description="fathom: ejercicios con tests, por tracks")
    sub = parser.add_subparsers(dest="cmd")
    for name in ("map", "next"):
        p = sub.add_parser(name)
        p.add_argument("track", nargs="?")
    for name in ("show", "hint", "test", "reset"):
        p = sub.add_parser(name)
        p.add_argument("exercise", help="track/ejercicio, o solo ejercicio")
    p = sub.add_parser("solution")
    p.add_argument("exercise", help="track/ejercicio, o solo ejercicio")
    p.add_argument("--force", action="store_true")
    p = sub.add_parser("serve")
    p.add_argument("--port", type=int, default=4818)
    p.add_argument("--no-browser", action="store_true")
    p.add_argument("--dev", action="store_true", help="solo la API; la web la sirve Vite (npm run dev)")
    p = sub.add_parser("verify")
    p.add_argument("spec", nargs="?", help="un track, track/ejercicio o ejercicio; sin nada, todos")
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
