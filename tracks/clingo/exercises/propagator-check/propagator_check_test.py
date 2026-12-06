import clingo
import pytest
from clingo import PropagatorCheckMode

from propagator_check import AtMostK, solve_at_most, solver_literals


def models_with(propagator, program, args=("0",)):
    ctl = clingo.Control(list(args))
    ctl.register_propagator(propagator)
    ctl.add(program)
    ctl.ground()
    found = []
    ctl.solve(on_model=lambda m: found.append(sorted(str(s) for s in m.symbols(shown=True))))
    return sorted(found)


# --- Tarea 1 ---------------------------------------------------------------

@pytest.mark.task(taskno=1)
def test_devuelve_un_literal_por_atomo():
    lits = solver_literals("{p(1..3)}.", "p", 1)
    assert set(lits) == {"p(1)", "p(2)", "p(3)"}
    assert all(isinstance(v, int) and v != 0 for v in lits.values())


@pytest.mark.task(taskno=1)
def test_atomos_independientes_tienen_literales_distintos():
    lits = solver_literals("{p(1..3)}.", "p", 1)
    assert len(set(lits.values())) == 3


@pytest.mark.task(taskno=1)
def test_atomos_equivalentes_comparten_literal():
    lits = solver_literals("{p(1)}. p(2) :- p(1). p(3) :- p(2).", "p", 1)
    assert lits["p(1)"] == lits["p(2)"] == lits["p(3)"]


@pytest.mark.task(taskno=1)
def test_los_hechos_comparten_el_literal_verdadero():
    lits = solver_literals("p(1). p(2). {p(3)}.", "p", 1)
    assert lits["p(1)"] == lits["p(2)"]
    assert lits["p(3)"] != lits["p(1)"]


@pytest.mark.task(taskno=1)
def test_solo_la_firma_pedida():
    lits = solver_literals("{p(1..2)}. q(X) :- p(X). p(1,2).", "p", 1)
    assert set(lits) == {"p(1)", "p(2)"}


# --- Tarea 2 ---------------------------------------------------------------

@pytest.mark.task(taskno=2)
def test_como_mucho_uno():
    assert models_with(AtMostK("p", 1, 1), "{p(1..3)}.") == [[], ["p(1)"], ["p(2)"], ["p(3)"]]


@pytest.mark.task(taskno=2)
def test_como_mucho_dos():
    found = models_with(AtMostK("p", 1, 2), "{p(1..4)}.")
    assert len(found) == 1 + 4 + 6
    assert all(len(m) <= 2 for m in found)


@pytest.mark.task(taskno=2)
def test_k_cero_solo_deja_el_modelo_vacio():
    assert models_with(AtMostK("p", 1, 0), "{p(1..3)}. {q}.") == [[], ["q"]]


@pytest.mark.task(taskno=2)
def test_no_toca_otras_firmas():
    found = models_with(AtMostK("p", 1, 1), "{p(1..2)}. {q(1..2)}.")
    assert ["q(1)", "q(2)"] in found
    assert ["p(1)", "q(1)", "q(2)"] in found
    assert len(found) == 3 * 4


@pytest.mark.task(taskno=2)
def test_cuenta_atomos_no_literales():
    # p(1) y p(2) comparten literal de solver: si p(1) es verdadero, hay DOS átomos p.
    program = "{p(1)}. p(2) :- p(1). {p(3)}."
    assert models_with(AtMostK("p", 1, 1), program) == [[], ["p(3)"]]


@pytest.mark.task(taskno=2)
def test_hechos_que_ya_superan_k_hacen_el_programa_insatisfacible():
    assert models_with(AtMostK("p", 1, 1), "p(1). p(2). {q}.") == []


@pytest.mark.task(taskno=2)
def test_aridad_dos():
    program = "{edge(1,2); edge(2,3); edge(1,3)}."
    found = models_with(AtMostK("edge", 2, 1), program)
    assert found == [[], ["edge(1,2)"], ["edge(1,3)"], ["edge(2,3)"]]


# --- Tarea 3 ---------------------------------------------------------------

@pytest.mark.task(taskno=3)
def test_modo_por_defecto_es_total():
    prop = AtMostK("p", 1, 1)
    models_with(prop, "{p(1..4)}.")
    assert prop.total_checks > 0
    assert prop.partial_checks == 0


@pytest.mark.task(taskno=3)
def test_modo_fixpoint_ve_asignaciones_parciales():
    prop = AtMostK("p", 1, 1, PropagatorCheckMode.Fixpoint)
    found = models_with(prop, "{p(1..4)}.")
    assert prop.partial_checks > 0
    assert found == [[], ["p(1)"], ["p(2)"], ["p(3)"], ["p(4)"]]


@pytest.mark.task(taskno=3)
def test_modo_both_ve_los_dos_tipos():
    prop = AtMostK("p", 1, 2, PropagatorCheckMode.Both)
    found = models_with(prop, "{p(1..4)}.")
    assert prop.partial_checks > 0 and prop.total_checks > 0
    assert len(found) == 11


@pytest.mark.task(taskno=3)
def test_el_resultado_no_depende_del_modo():
    program = "{p(1..5)}. :- p(1), not p(2)."
    results = [models_with(AtMostK("p", 1, 2, mode), program)
               for mode in (None, PropagatorCheckMode.Total, PropagatorCheckMode.Fixpoint, PropagatorCheckMode.Both)]
    assert all(r == results[0] for r in results)


# --- Tarea 4 ---------------------------------------------------------------

@pytest.mark.task(taskno=4)
def test_solve_at_most_basico():
    assert solve_at_most("{p(1..3)}.", "p", 1, 1) == [[], ["p(1)"], ["p(2)"], ["p(3)"]]


@pytest.mark.task(taskno=4)
def test_solve_at_most_respeta_show():
    program = "{p(1..3)}. q(X) :- p(X). #show q/1."
    assert solve_at_most(program, "p", 1, 1) == [[], ["q(1)"], ["q(2)"], ["q(3)"]]


@pytest.mark.task(taskno=4)
@pytest.mark.parametrize("threads", [1, 2, 4])
def test_solve_at_most_con_varios_hilos(threads):
    program = "{p(1..5)}. {q(1..2)}."
    expected = solve_at_most(program, "p", 1, 2, threads=1)
    assert solve_at_most(program, "p", 1, 2, threads=threads) == expected
    assert len(expected) == (1 + 5 + 10) * 4


@pytest.mark.task(taskno=4)
def test_solve_at_most_insatisfacible():
    assert solve_at_most("{p(1..3)}. :- not p(1). :- not p(2).", "p", 1, 1) == []
