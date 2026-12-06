import clingo
import pytest

from solve_control import brave_by_hand, cautious_by_hand, minimal_models, project_builtin, project_by_hand

# 3 átomos p visibles y 2^30 combinaciones de q que no interesan.
NOISY = "{ p(1..3) }. { q(1..30) }."

HITTING = """
set(1,a). set(1,b). set(2,b). set(2,c). set(3,a). set(3,c). set(4,d).
elem(E) :- set(_,E).
{ pick(E) : elem(E) }.
:- set(S,_), not hit(S).
hit(S) :- set(S,E), pick(E).
"""


def _all_models(program):
    ctl = clingo.Control(["0"])
    ctl.add(program)
    ctl.ground()
    models = []
    ctl.solve(on_model=lambda m: models.append({str(s) for s in m.symbols(atoms=True)}))
    return models


ALL_P = [[], ["p(1)"], ["p(1)", "p(2)"], ["p(1)", "p(2)", "p(3)"], ["p(1)", "p(3)"],
         ["p(2)"], ["p(2)", "p(3)"], ["p(3)"]]


@pytest.mark.task(taskno=1)
def test_proyeccion_simple():
    assert project_by_hand("{ p(1..2) }. { q(1..2) }.", "p", 1) == [[], ["p(1)"], ["p(1)", "p(2)"], ["p(2)"]]


@pytest.mark.task(taskno=1)
def test_proyeccion_no_enumera_el_ruido():
    assert project_by_hand(NOISY, "p", 1) == ALL_P


@pytest.mark.task(taskno=1)
def test_proyeccion_con_dependencias():
    program = "{ a(1..3) }. b(X) :- a(X), X > 1. { c }."
    assert project_by_hand(program, "b", 1) == [[], ["b(2)"], ["b(2)", "b(3)"], ["b(3)"]]


@pytest.mark.task(taskno=1)
def test_predicado_inexistente():
    assert project_by_hand("{ a; b }.", "zz", 2) == [[]]


@pytest.mark.task(taskno=1)
def test_insatisfacible():
    assert project_by_hand("a. :- a.", "a", 0) == []


@pytest.mark.task(taskno=2)
def test_builtin_coincide():
    assert project_builtin(NOISY, "p", 1) == ALL_P


@pytest.mark.task(taskno=2)
def test_builtin_con_dependencias():
    program = "{ a(1..3) }. b(X) :- a(X), X > 1. { c }."
    assert project_builtin(program, "b", 1) == project_by_hand(program, "b", 1)


@pytest.mark.task(taskno=2)
def test_builtin_aridad_distinta():
    program = "{ p(1); p(1,2) }."
    assert project_builtin(program, "p", 2) == [[], ["p(1,2)"]]


@pytest.mark.task(taskno=3)
def test_conjuntos_de_impacto_minimos():
    assert minimal_models(HITTING, "pick", 1) == [
        ["pick(a)", "pick(b)", "pick(d)"],
        ["pick(a)", "pick(c)", "pick(d)"],
        ["pick(b)", "pick(c)", "pick(d)"],
    ]


@pytest.mark.task(taskno=3)
def test_minimo_vacio():
    assert minimal_models("{ p(1..3) }.", "p", 1) == [[]]


@pytest.mark.task(taskno=3)
def test_minimos_con_ruido():
    program = "1 { p(1..3) }. { q(1..25) }."
    assert minimal_models(program, "p", 1) == [["p(1)"], ["p(2)"], ["p(3)"]]


@pytest.mark.task(taskno=3)
def test_minimos_de_insatisfacible():
    assert minimal_models("a. :- a.", "a", 0) == []


@pytest.mark.task(taskno=4)
def test_valientes():
    program = "1 { a; b; c } 2. :- a, c. d :- a. d :- b."
    assert brave_by_hand(program) == ["a", "b", "c", "d"]


@pytest.mark.task(taskno=4)
def test_valientes_coinciden_con_enumeracion():
    union = set().union(*_all_models(HITTING))
    assert brave_by_hand(HITTING) == sorted(union)


@pytest.mark.task(taskno=4)
def test_valientes_con_ruido():
    assert len(brave_by_hand("{ q(1..40) }. r :- q(7), q(8).")) == 41


@pytest.mark.task(taskno=4)
def test_valientes_insatisfacible():
    assert brave_by_hand("a. :- a.") is None


@pytest.mark.task(taskno=4)
def test_valientes_solo_hechos():
    assert brave_by_hand("a. b.") == ["a", "b"]


@pytest.mark.task(taskno=5)
def test_prudentes():
    assert cautious_by_hand("1 { a; b } 2. c. d :- a. d :- b.") == ["c", "d"]


@pytest.mark.task(taskno=5)
def test_prudentes_coinciden_con_enumeracion():
    models = _all_models(HITTING)
    inter = set.intersection(*models)
    assert cautious_by_hand(HITTING) == sorted(inter)


@pytest.mark.task(taskno=5)
def test_prudentes_con_ruido():
    assert cautious_by_hand("{ q(1..40) }. f. g :- f.") == ["f", "g"]


@pytest.mark.task(taskno=5)
def test_prudentes_vacias():
    assert cautious_by_hand("1 { a; b } 1.") == []


@pytest.mark.task(taskno=5)
def test_prudentes_insatisfacible():
    assert cautious_by_hand("a. :- a.") is None
