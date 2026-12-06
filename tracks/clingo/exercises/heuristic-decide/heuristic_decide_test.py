import clingo
import pytest

import heuristic_decide
from heuristic_decide import PreferenceHeuristic, first_model, first_model_domain, heuristic_directives


@pytest.fixture(autouse=True)
def guard_decide(monkeypatch):
    """Si decide devuelve un literal ya asignado, clasp te vuelve a llamar sin fin.

    Este guardia convierte ese cuelgue en un fallo legible.
    """
    original = PreferenceHeuristic.decide

    def guarded(self, thread_id, assignment, fallback):
        lit = original(self, thread_id, assignment, fallback)
        if lit != 0 and not assignment.is_free(lit):
            raise AssertionError(
                f"decide devolvió {lit}, que ya está asignado. clasp volvería a llamar "
                "a decide indefinidamente: devuelve solo literales libres o 0."
            )
        return lit

    monkeypatch.setattr(heuristic_decide.PreferenceHeuristic, "decide", guarded)

GRAPH = """
node(1..4). edge(1,2). edge(2,3). edge(3,4). edge(4,1). edge(1,3).
color(r;g;b).
1 { paint(N,C) : color(C) } 1 :- node(N).
:- edge(X,Y), paint(X,C), paint(Y,C).
#show paint/2.
"""


def first_with(prop, program):
    ctl = clingo.Control(["--models=1"])
    ctl.register_propagator(prop)
    ctl.add(program)
    ctl.ground()
    out = []
    ctl.solve(on_model=lambda m: out.append(sorted(str(s) for s in m.symbols(shown=True))))
    return out[0] if out else None


# --- Tarea 1 ---------------------------------------------------------------

@pytest.mark.task(taskno=1)
def test_todo_verdadero():
    prefs = [(f"p({i})", True) for i in range(1, 6)]
    assert first_with(PreferenceHeuristic(prefs), "{p(1..5)}.") == [f"p({i})" for i in range(1, 6)]


@pytest.mark.task(taskno=1)
def test_todo_falso():
    prefs = [(f"p({i})", False) for i in range(1, 6)]
    assert first_with(PreferenceHeuristic(prefs), "{p(1..5)}.") == []


@pytest.mark.task(taskno=1)
def test_signos_mezclados():
    prefs = [("p(1)", True), ("p(2)", False), ("p(3)", True)]
    assert first_with(PreferenceHeuristic(prefs), "{p(1..3)}.") == ["p(1)", "p(3)"]


@pytest.mark.task(taskno=1)
def test_el_orden_importa():
    program = "1 { p(1..3) } 1."
    assert first_with(PreferenceHeuristic([("p(3)", True), ("p(1)", True)]), program) == ["p(3)"]
    assert first_with(PreferenceHeuristic([("p(2)", True), ("p(3)", True)]), program) == ["p(2)"]


@pytest.mark.task(taskno=1)
def test_cuenta_decisiones_y_cede_cuando_no_le_queda_nada():
    prop = PreferenceHeuristic([("p(1)", True)])
    first_with(prop, "{p(1..4)}.")
    assert prop.decisions >= 1
    assert prop.fallbacks >= 1


@pytest.mark.task(taskno=1)
def test_ignora_atomos_que_no_existen():
    prefs = [("nada(7)", True), ("p(2)", True)]
    assert first_with(PreferenceHeuristic(prefs), "1 { p(1..3) } 1.") == ["p(2)"]


@pytest.mark.task(taskno=1)
def test_no_devuelve_literales_ya_asignados():
    # p(1) es un hecho y p(2) queda fijado por propagación: decide no puede devolverlos.
    prefs = [("p(1)", False), ("p(2)", True), ("p(3)", True)]
    result = first_with(PreferenceHeuristic(prefs), "p(1). {p(2..3)}. :- p(2).")
    assert result == ["p(1)", "p(3)"]


# --- Tarea 2 ---------------------------------------------------------------

@pytest.mark.task(taskno=2)
def test_first_model_colorea_segun_preferencias():
    prefs = [("paint(1,b)", True), ("paint(2,r)", True), ("paint(3,g)", True), ("paint(4,r)", True)]
    assert first_model(GRAPH, prefs) == ["paint(1,b)", "paint(2,r)", "paint(3,g)", "paint(4,r)"]


@pytest.mark.task(taskno=2)
def test_first_model_otro_coloreado():
    prefs = [("paint(1,g)", True), ("paint(3,r)", True), ("paint(2,b)", True), ("paint(4,b)", True)]
    assert first_model(GRAPH, prefs) == ["paint(1,g)", "paint(2,b)", "paint(3,r)", "paint(4,b)"]


@pytest.mark.task(taskno=2)
def test_first_model_insatisfacible():
    assert first_model("a. :- a.", [("a", False)]) is None


@pytest.mark.task(taskno=2)
def test_first_model_preferencia_imposible_no_rompe_nada():
    # Preferir p(1) falso es imposible; el modelo sigue siendo correcto.
    assert first_model("{p(1..2)}. :- not p(1).", [("p(1)", False), ("p(2)", False)]) == ["p(1)"]


# --- Tarea 3 ---------------------------------------------------------------

@pytest.mark.task(taskno=3)
def test_directivas_son_parseables():
    text = heuristic_directives([("p(1)", True), ("q(a,b)", False)])
    ctl = clingo.Control()
    ctl.add("{p(1); q(a,b)}.")
    ctl.add(text)
    ctl.ground()


@pytest.mark.task(taskno=3)
def test_directivas_una_por_preferencia():
    text = heuristic_directives([("p(1)", True), ("p(2)", False), ("p(3)", True)])
    lines = [l for l in text.splitlines() if l.strip()]
    assert len(lines) == 3
    assert all(l.lstrip().startswith("#heuristic") for l in lines)


@pytest.mark.task(taskno=3)
def test_directivas_niveles_decrecientes():
    text = heuristic_directives([("p(1)", True), ("p(2)", False)])
    first, second = [l for l in text.splitlines() if l.strip()]
    assert "p(1)" in first and "true" in first
    assert "p(2)" in second and "false" in second


# --- Tarea 4 ---------------------------------------------------------------

@pytest.mark.task(taskno=4)
@pytest.mark.parametrize("prefs", [
    [(f"p({i})", True) for i in range(1, 6)],
    [(f"p({i})", False) for i in range(1, 6)],
    [("p(1)", True), ("p(2)", False), ("p(3)", True)],
])
def test_dominio_coincide_con_decide_en_elecciones_libres(prefs):
    program = "{p(1..5)}."
    expected = first_model(program, prefs + [(f"p({i})", False) for i in range(1, 6)])
    assert first_model_domain(program, prefs + [(f"p({i})", False) for i in range(1, 6)]) == expected


@pytest.mark.task(taskno=4)
def test_dominio_colorea_igual():
    prefs = [("paint(1,b)", True), ("paint(2,r)", True), ("paint(3,g)", True), ("paint(4,r)", True)]
    assert first_model_domain(GRAPH, prefs) == first_model(GRAPH, prefs)


@pytest.mark.task(taskno=4)
def test_sin_la_opcion_domain_no_hay_efecto():
    # Comprobación del concepto: #heuristic sin --heuristic=Domain no cambia la búsqueda.
    prefs = [(f"p({i})", True) for i in range(1, 6)]
    ctl = clingo.Control(["--models=1"])
    ctl.add("{p(1..5)}.")
    ctl.add(heuristic_directives(prefs))
    ctl.ground()
    out = []
    ctl.solve(on_model=lambda m: out.append(len(m.symbols(shown=True))))
    assert out == [0]
    assert len(first_model_domain("{p(1..5)}.", prefs)) == 5
