import re

import pytest

from ground_observer import count_rules, ground_text, output_table, rules_by_step

KINDS = {"fact", "normal", "constraint", "disjunctive", "choice", "weight", "minimize", "external"}


@pytest.mark.task(taskno=1)
def test_todas_las_claves_aunque_sean_cero():
    counts = count_rules("a.")
    assert set(counts) == KINDS
    assert counts["fact"] == 1
    assert sum(counts.values()) == 1


@pytest.mark.task(taskno=1)
def test_tipos_basicos():
    program = "p(1..2). {q(X)} :- p(X). r :- q(1), not q(2). :- q(1), q(2). a | b."
    assert count_rules(program) == {
        "fact": 2, "normal": 1, "constraint": 1, "disjunctive": 1,
        "choice": 2, "weight": 0, "minimize": 0, "external": 0,
    }


@pytest.mark.task(taskno=1)
def test_agregados_minimize_y_externos():
    program = ("1 { s(1); s(2) } 1. t :- #count{ X : s(X) } >= 1. "
               "#minimize{ 1,X : s(X) }. #external e. u :- e.")
    counts = count_rules(program)
    assert counts["weight"] >= 2
    assert counts["minimize"] == 1
    assert counts["external"] == 1
    assert counts["choice"] == 1


@pytest.mark.task(taskno=1)
def test_programa_determinista_solo_hechos():
    counts = count_rules("p(1..3). q(X) :- p(X), X > 1.")
    assert counts["fact"] == 5
    assert counts["normal"] == 0


@pytest.mark.task(taskno=2)
def test_hechos_con_atomo_cero():
    names, facts = output_table("p(1..2). {r}. s :- r.")
    assert facts == ["p(1)", "p(2)"]
    assert sorted(names.values()) == ["r", "s"]
    assert all(isinstance(a, int) and a > 0 for a in names)


@pytest.mark.task(taskno=2)
def test_respeta_show():
    names, facts = output_table("p(1..2). q :- p(1). {r}. #show r/0. #show q/0.")
    assert facts == ["q"]
    assert list(names.values()) == ["r"]


@pytest.mark.task(taskno=2)
def test_atomos_distintos_numeros_distintos():
    names, _ = output_table("{a; b; c}.")
    assert sorted(names.values()) == ["a", "b", "c"]
    assert len(set(names)) == 3


@pytest.mark.task(taskno=3)
def test_reglas_basicas():
    assert ground_text("a. {b}. c :- b, not d. {d}. :- c, d. e | f :- b.") == [
        ":- c, d.",
        "a.",
        "c :- b, not d.",
        "e | f :- b.",
        "{b}.",
        "{d}.",
    ]


@pytest.mark.task(taskno=3)
def test_atomos_ocultos_toman_nombre_de_symbolic_atoms():
    assert ground_text("p(1..2). q :- p(1). #show q/0.") == ["p(1).", "p(2).", "q."]


@pytest.mark.task(taskno=3)
def test_externos():
    assert ground_text("#external e. u :- e.") == ["#external e.", "u :- e."]


@pytest.mark.task(taskno=3)
def test_minimize():
    lines = ground_text("{s(1); s(2)}. #minimize{ 1,X : s(X) }.")
    assert "#minimize { 1@0: s(1); 1@0: s(2) }." in lines


@pytest.mark.task(taskno=3)
def test_reglas_de_peso_y_auxiliares():
    lines = ground_text("{x(1..3)}. ok :- 2 #sum{ 1,X : x(X) }.")
    assert "{x(1)}." in lines and "{x(2)}." in lines and "{x(3)}." in lines
    assert any(re.fullmatch(r"ok :- #\d+\.", l) for l in lines)
    assert any(re.fullmatch(r"#\d+ :- 2 \{ x\(1\)=1; x\(2\)=1; x\(3\)=1 \}\.", l) for l in lines)


@pytest.mark.task(taskno=3)
def test_lineas_ordenadas_y_sin_repetir():
    lines = ground_text("a. a. b :- a.")
    assert lines == sorted(set(lines))
    assert lines == ["a.", "b."]


@pytest.mark.task(taskno=4)
def test_un_paso_por_grounding():
    program = "{a}.\n#program step(k).\nq(k) :- a.\n{r(k)}."
    assert rules_by_step(program, 3) == [1, 2, 2, 2]


@pytest.mark.task(taskno=4)
def test_solo_base():
    assert rules_by_step("p(1..3).", 0) == [3]


@pytest.mark.task(taskno=4)
def test_pasos_con_hechos():
    assert rules_by_step("p(1..3).\n#program step(k).\nq(k).", 2) == [3, 1, 1]
