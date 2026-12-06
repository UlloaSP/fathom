#!/usr/bin/env python3
"""Catálogo de fathom para la web: lo que devuelven /api/tracks y /api/tracks/<track>.

Lee el track.json de cada track, los .meta/config.json, los .docs/*.md y el
código de cada ejercicio; convierte el Markdown en HTML con resaltado de
sintaxis y calcula tu progreso con clingo (literalmente: el estado de un track
es el answer set de un programa lógico).
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

import clingo
import markdown
from markdown.extensions.toc import slugify_unicode
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexer import RegexLexer, bygroups
from pygments.lexers import PythonLexer, TextLexer
from pygments.token import Comment, Keyword, Name, Number, Operator, Punctuation, String, Text

ROOT = Path(__file__).resolve().parent


# --------------------------------------------------------------------------
# Resaltado de sintaxis
# --------------------------------------------------------------------------

class AspLexer(RegexLexer):
    """Lexer mínimo para el lenguaje de entrada de clingo."""

    name = "ASP"
    aliases = ["asp", "clingo", "lp"]
    tokens = {
        "root": [
            (r"%\*.*?\*%", Comment.Multiline),
            (r"%.*?$", Comment.Single),
            (r"#(program|show|const|minimize|maximize|minimise|maximise|external|include|"
             r"theory|script|end|defined|project|heuristic|edge|count|sum|sum\+|min|max|"
             r"inf|sup|infimum|supremum|true|false)\b", Keyword),
            (r"\bnot\b", Keyword),
            (r"&[a-z_]\w*", Name.Decorator),
            (r"@[a-z_]\w*", Name.Function),
            (r'"(\\\\|\\"|[^"])*"', String),
            (r"\b[0-9]+\b", Number),
            (r"\b_*[A-Z]\w*\b", Name.Variable),
            (r"\b_\b", Name.Variable),
            (r"(\b_*[a-z]\w*)(\()", bygroups(Name.Function, Punctuation)),
            (r"\b_*[a-z]\w*\b", Name.Constant),
            (r":-|:~|\.\.|<=|>=|!=|==|<|>|=|\+|-|\*|/|\\|\*\*|\||&|\^|~|\?", Operator),
            (r"[(){}\[\],;:.@]", Punctuation),
            (r"\s+", Text),
            (r".", Text),
        ]
    }


_FORMATTER = HtmlFormatter(nowrap=True)
_LEXERS = {"python": PythonLexer, "py": PythonLexer, "asp": AspLexer, "clingo": AspLexer,
           "prolog": AspLexer, "lp": AspLexer}


def highlight_code(code: str, lang: str) -> str:
    lexer_cls = _LEXERS.get(lang.lower(), TextLexer)
    return highlight(code, lexer_cls(), _FORMATTER).rstrip("\n")


def code_block(code: str, lang: str) -> str:
    label = {"python": "Python", "py": "Python", "asp": "ASP", "clingo": "ASP", "prolog": "ASP",
             "lp": "ASP", "text": "", "": ""}.get(lang.lower(), lang)
    attr = f' data-lang="{html.escape(label)}"' if label else ""
    return f'<pre class="code"{attr}><code>{highlight_code(code, lang)}</code></pre>'


# --------------------------------------------------------------------------
# Markdown
# --------------------------------------------------------------------------

_FENCE = re.compile(r"^```([\w+-]*)[ \t]*\n(.*?)^```[ \t]*$", re.S | re.M)


def render_markdown(text: str) -> tuple[str, list[dict]]:
    """Devuelve (html, índice de h2) para un documento."""
    blocks: list[str] = []

    def stash(match: re.Match) -> str:
        blocks.append(code_block(match.group(2).rstrip("\n"), match.group(1) or "text"))
        return f"\n\nCODEBLOCK{len(blocks) - 1}END\n\n"

    text = _FENCE.sub(stash, text)
    md = markdown.Markdown(
        extensions=["tables", "toc", "sane_lists"],
        extension_configs={"toc": {"slugify": slugify_unicode, "toc_depth": "2"}},
    )
    out = md.convert(text)
    out = re.sub(r"<p>CODEBLOCK(\d+)END</p>", lambda m: blocks[int(m.group(1))], out)
    out = out.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")
    out = re.sub(r'<a href="(https?://[^"]+)">', r'<a href="\1" target="_blank" rel="noopener">', out)
    toc = [{"id": t["id"], "name": html.unescape(t["name"])}
           for top in md.toc_tokens for t in ([top] if top["level"] == 2 else top.get("children", []))
           if t["level"] == 2]
    return out, toc


# --------------------------------------------------------------------------
# Progreso, calculado con clingo
# --------------------------------------------------------------------------

PROGRESS_RULES = """\
#defined completado/1.
bloqueado(E) :- ejercicio(E), requiere(E,P), not completado(P).
disponible(E) :- ejercicio(E), not completado(E), not bloqueado(E).
#show completado/1.
#show disponible/1."""


def atom_name(slug: str) -> str:
    return slug.replace("-", "_")


def compute_progress(track: dict, completed: list[str]) -> dict:
    """Estado de cada ejercicio (completado, disponible, bloqueado) según clingo."""
    facts = []
    for slug, meta in track["exercises"].items():
        facts.append(clingo.Function("ejercicio", [clingo.Function(atom_name(slug))]))
        for pre in meta["prerequisites"]:
            facts.append(clingo.Function("requiere", [clingo.Function(atom_name(slug)),
                                                      clingo.Function(atom_name(pre))]))
    for slug in completed:
        if slug in track["exercises"]:
            facts.append(clingo.Function("completado", [clingo.Function(atom_name(slug))]))

    ctl = clingo.Control()
    ctl.add("".join(f"{f}." for f in facts) + PROGRESS_RULES)
    ctl.ground()
    shown: list[str] = []
    ctl.solve(on_model=lambda m: shown.extend(str(s) for s in m.symbols(shown=True)))

    by_atom = {atom_name(s): s for s in track["exercises"]}
    status = {slug: "bloqueado" for slug in track["exercises"]}
    for sym in shown:
        pred, arg = sym[:-1].split("(", 1)
        status[by_atom[arg]] = pred
    done_facts = [f"completado({atom_name(s)})." for s in completed if s in track["exercises"]]
    return {
        "status": status,
        "facts": done_facts,
        "rules": PROGRESS_RULES,
        "answer": sorted(shown, key=lambda a: (not a.startswith("completado"), a)),
        "n_exercises": len(track["exercises"]),
        "n_requires": sum(len(m["prerequisites"]) for m in track["exercises"].values()),
    }


# --------------------------------------------------------------------------
# Construcción
# --------------------------------------------------------------------------

def read(path: Path) -> str:
    return path.read_text(encoding="utf-8") if path.exists() else ""


def inline_markdown(text: str) -> str:
    """Una frase de Markdown (con `código`, *énfasis*...) a HTML sin <p>."""
    out = markdown.markdown(text or "")
    return re.sub(r"^<p>(.*)</p>$", r"\1", out, flags=re.S)


def progress_payload(track: dict, completed: dict) -> dict:
    """Progreso calculado con clingo, más el bloque de código de la portada."""
    prog = compute_progress(track, list(completed))
    return {
        "progress": prog,
        "hero": {
            "facts": code_block("\n".join(prog["facts"]) or "% todavía ningún completado/1", "asp"),
            "rules": code_block(prog["rules"], "asp"),
        },
        "completedOn": {s: d for s, d in completed.items() if s in track["exercises"]},
    }


def track_summary(track: dict, completed: dict) -> dict:
    """Lo que la lista de tracks enseña de cada uno, sin renderizar ejercicios."""
    slugs = [s for lv in track["levels"] for s in lv["exercises"]]
    done = [s for s in slugs if s in completed]
    return {
        "id": track["id"],
        "name": track["name"],
        "subtitle": track["subtitle"],
        "headline": track.get("headline", track["name"]),
        "targets": track.get("targets", ""),
        "nExercises": len(slugs),
        "nLevels": len(track["levels"]),
        "done": len(done),
        "started": bool(done),
    }


def track_data(track: dict) -> dict:
    """Todo lo que la web necesita de un track, salvo el progreso."""
    exercises = {}
    for slug, meta in track["exercises"].items():
        folder = track["exercises_dir"] / slug
        intro, intro_toc = render_markdown(read(folder / ".docs" / "introduction.md"))
        instr, _ = render_markdown(read(folder / ".docs" / "instructions.md"))
        hints, _ = render_markdown(read(folder / ".docs" / "hints.md"))
        module = meta.get("module", atom_name(slug))
        # La plantilla original vive en .meta/stub.py; <modulo>.py es ya tu solución.
        stub = read(folder / ".meta" / "stub.py") or read(folder / f"{module}.py")
        tests = read(folder / f"{module}_test.py")
        exemplar = read(folder / ".meta" / "exemplar.py")
        exercises[slug] = {
            **{k: meta.get(k) for k in ("title", "blurb", "difficulty", "prerequisites", "concepts", "level")},
            "slug": slug,
            "atom": atom_name(slug),
            "module": module,
            "path": f"tracks/{track['id']}/exercises/{slug}/{module}.py",
            "missing": bool(meta.get("missing")),
            "completedOn": None,
            "intro": intro,
            "toc": intro_toc,
            "instructions": instr,
            "hints": hints,
            "stub": code_block(stub, "python") if stub else "",
            "tests": code_block(tests, "python") if tests else "",
            "exemplar": code_block(exemplar, "python") if exemplar else "",
            "words": len(re.findall(r"\w+", read(folder / ".docs" / "introduction.md"))),
            "nTests": len(re.findall(r"^def test_", tests, re.M)),
        }
    index = track.get("index", {})
    return {
        "id": track["id"],
        "name": track["name"],
        "subtitle": track["subtitle"],
        "headline": track.get("headline", track["name"]),
        "lead": inline_markdown(track.get("lead", "")),
        "targets": track.get("targets", ""),
        "solver": f"clingo {clingo.__version__}",
        "conceptsLabel": track.get("conceptsLabel", "Conceptos que practicas"),
        "solutionNote": inline_markdown(track.get("solutionNote", "")),
        "index": {
            "title": index.get("title", "Índice de conceptos"),
            "lead": inline_markdown(index.get("lead", "")),
            "example": index.get("example", ""),
            "module": index.get("module", ""),
        },
        "levels": [{k: lv[k] for k in ("slug", "title", "summary", "exercises", "number")}
                   for lv in track["levels"]],
        "exercises": exercises,
    }


def with_progress(data: dict, track: dict, completed: dict) -> dict:
    """Copia superficial de `data` con el progreso actual encima."""
    payload = progress_payload(track, completed)
    exercises = {slug: {**ex, "completedOn": payload["completedOn"].get(slug)}
                 for slug, ex in data["exercises"].items()}
    return {**data, "exercises": exercises, "progress": payload["progress"], "hero": payload["hero"]}
