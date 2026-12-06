import pytest

from program_parts import StepGrounder, ground_parts, next_step_domain, steps_until

PARTS_PROGRAM = """
a.
#program step(t).
p(t).
#program pair(x, y).
r(x, y).
#program extra.
e.
"""


@pytest.mark.task(taskno=1)
def test_solo_base():
    assert ground_parts(PARTS_PROGRAM, [("base", [])]) == [["a"]]


@pytest.mark.task(taskno=1)
def test_parte_con_parametro_numerico():
    assert ground_parts(PARTS_PROGRAM, [("step", [3])]) == [["p(3)"]]


@pytest.mark.task(taskno=1)
def test_varias_partes_a_la_vez():
    result = ground_parts(PARTS_PROGRAM, [("base", []), ("step", [1]), ("step", [2]), ("extra", [])])
    assert result == [["a", "e", "p(1)", "p(2)"]]


@pytest.mark.task(taskno=1)
def test_cadenas_son_constantes_no_strings():
    assert ground_parts(PARTS_PROGRAM, [("pair", ["lunes", 7])]) == [["r(lunes,7)"]]


@pytest.mark.task(taskno=1)
def test_parte_inexistente_no_instancia_nada():
    # Ni el nombre desconocido ni la aridad equivocada producen error.
    assert ground_parts(PARTS_PROGRAM, [("nada", []), ("step", [])]) == [[]]


@pytest.mark.task(taskno=1)
def test_parametro_y_eleccion():
    program = "#program step(t). {p(t)}."
    assert ground_parts(program, [("step", [5])]) == [[], ["p(5)"]]


COUNTER = """
c(0).
#program step(t).
c(t) :- c(t-1), not stop(t).
stop(3).
#show c/1.
"""


@pytest.mark.task(taskno=2)
def test_steps_acumulan_atomos():
    assert steps_until(COUNTER, 2) == [["c(0)"], ["c(0)", "c(1)"], ["c(0)", "c(1)", "c(2)"]]


@pytest.mark.task(taskno=2)
def test_steps_regla_que_se_corta():
    result = steps_until(COUNTER, 4)
    assert result[3] == ["c(0)", "c(1)", "c(2)"]
    assert result[4] == ["c(0)", "c(1)", "c(2)"]


@pytest.mark.task(taskno=2)
def test_steps_con_paso_insatisfacible():
    program = "#program step(t). :- t = 2."
    assert steps_until(program, 3) == [[], [], None, None]


@pytest.mark.task(taskno=2)
def test_steps_n_cero_solo_base():
    assert steps_until(COUNTER, 0) == [["c(0)"]]


CHOICE = """
#program step(t).
{ p(t) }.
"""


@pytest.mark.task(taskno=3)
def test_stepgrounder_primera_vez_true():
    g = StepGrounder(CHOICE)
    assert g.ground("step", 1) is True
    assert g.solve() == [[], ["p(1)"]]


@pytest.mark.task(taskno=3)
def test_stepgrounder_repeticion_tras_resolver_no_rompe():
    g = StepGrounder(CHOICE)
    g.ground("step", 1)
    g.solve()
    # Instanciar otra vez step(1) tras resolver lanzaría
    # "redefinition of atom"; StepGrounder debe evitarlo.
    assert g.ground("step", 1) is False
    assert g.solve() == [[], ["p(1)"]]


@pytest.mark.task(taskno=3)
def test_stepgrounder_argumentos_distintos_si_se_instancian():
    g = StepGrounder(CHOICE)
    assert g.ground("step", 1) is True
    g.solve()
    assert g.ground("step", 2) is True
    assert g.solve() == [[], ["p(1)"], ["p(1)", "p(2)"], ["p(2)"]]


@pytest.mark.task(taskno=3)
def test_stepgrounder_distingue_numero_y_constante():
    g = StepGrounder("#program tag(x). t(x).")
    assert g.ground("tag", 1) is True
    assert g.ground("tag", "a") is True
    assert g.ground("tag", 1) is False
    assert g.solve() == [["t(1)", "t(a)"]]


@pytest.mark.task(taskno=3)
def test_control_desnudo_si_falla():
    # Este test documenta el problema que resuelve StepGrounder.
    import clingo

    ctl = clingo.Control()
    ctl.add(CHOICE)
    ctl.ground([("step", [clingo.Number(1)])])
    ctl.solve()
    with pytest.raises(RuntimeError, match="redefinition"):
        ctl.ground([("step", [clingo.Number(1)])])


CLEANUP = """
{ p(1..3) }.
:- p(2).
q :- p(2).
#program next.
r(X) :- p(X).
s :- q.
"""


@pytest.mark.task(taskno=4)
def test_dominio_con_limpieza():
    assert next_step_domain(CLEANUP, "next", cleanup=True) == ["p(1)", "p(3)", "r(1)", "r(3)"]


@pytest.mark.task(taskno=4)
def test_dominio_sin_limpieza():
    assert next_step_domain(CLEANUP, "next", cleanup=False) == [
        "p(1)", "p(2)", "p(3)", "q", "r(1)", "r(2)", "r(3)", "s",
    ]
