import pytest

from atom_inspector import atom_table, empty_signatures, facts_before_after, literals


@pytest.mark.task(taskno=1)
def test_tabla_basica():
    program = "p(1..2). { q(X) } :- p(X). #external e."
    assert atom_table(program) == [
        ("e", "external"),
        ("p(1)", "fact"),
        ("p(2)", "fact"),
        ("q(1)", "rule"),
        ("q(2)", "rule"),
    ]


@pytest.mark.task(taskno=1)
def test_reglas_deterministas_se_convierten_en_hechos():
    # gringo evalúa r y s por completo: acaban como hechos.
    program = "p(1..3). r(X) :- p(X), X > 1. s :- not t."
    assert atom_table(program) == [
        ("p(1)", "fact"), ("p(2)", "fact"), ("p(3)", "fact"),
        ("r(2)", "fact"), ("r(3)", "fact"), ("s", "fact"),
    ]


@pytest.mark.task(taskno=1)
def test_atomos_imposibles_no_estan():
    program = "{ a }. b :- a. c :- d."
    assert atom_table(program) == [("a", "rule"), ("b", "rule")]


@pytest.mark.task(taskno=1)
def test_show_no_cambia_la_tabla():
    assert atom_table("a. b. #show a/0.") == [("a", "fact"), ("b", "fact")]


@pytest.mark.task(taskno=1)
def test_negacion_clasica():
    assert atom_table("-p(1). p(2).") == [("-p(1)", "fact"), ("p(2)", "fact")]


@pytest.mark.task(taskno=2)
def test_firmas_sin_atomos():
    program = "p(1..3). s(X) :- p(X), X > 5. u :- v. ok."
    assert empty_signatures(program) == ["s/1", "u/0", "v/0"]


@pytest.mark.task(taskno=2)
def test_firma_negativa():
    program = "p(1). q :- -p(2)."
    assert empty_signatures(program) == ["-p/1", "q/0"]


@pytest.mark.task(taskno=2)
def test_show_no_crea_firmas():
    assert empty_signatures("a. #show z/2.") == []


@pytest.mark.task(taskno=2)
def test_todo_instanciado():
    assert empty_signatures("{ a; b }. c :- a.") == []


@pytest.mark.task(taskno=3)
def test_literales_existentes_y_ausentes():
    result = literals("{ a; b }. #external e.", ["a", "b", "e", "zzz"])
    assert set(result) == {"a", "b", "e", "zzz"}
    assert result["zzz"] is None
    lits = [result["a"], result["b"], result["e"]]
    assert all(isinstance(x, int) and x > 0 for x in lits)
    assert len(set(lits)) == 3


@pytest.mark.task(taskno=3)
def test_literal_con_argumentos_y_negacion():
    result = literals("{ p(1) }. -q(\"x\").", ["p(1)", "p(2)", "-q(\"x\")", "q(\"x\")"])
    assert isinstance(result["p(1)"], int)
    assert result["p(2)"] is None
    assert isinstance(result['-q("x")'], int)
    assert result['q("x")'] is None


@pytest.mark.task(taskno=4)
def test_el_solver_descubre_hechos():
    program = "{ a }. b :- a. :- not a."
    assert facts_before_after(program) == ([], ["a", "b"])


@pytest.mark.task(taskno=4)
def test_los_falsos_no_se_vuelven_hechos():
    program = "f. { p(1..3) }. :- p(2)."
    before, after = facts_before_after(program)
    assert before == ["f"]
    assert after == ["f"]


@pytest.mark.task(taskno=4)
def test_lo_que_sigue_abierto_no_cambia():
    program = "{ a }. b :- a. b :- not a."
    assert facts_before_after(program) == ([], [])
