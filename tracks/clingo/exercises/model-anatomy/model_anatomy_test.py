import pytest

from model_anatomy import anatomy, consequences, count_models_with, model_metadata, truth_table


PROGRAM = "p(1..2). {q(X)} :- p(X). r :- q(1), q(2). #show q/1. #show t(X) : q(X)."


@pytest.mark.task(taskno=1)
def test_anatomia_de_un_programa_con_eleccion():
    result = anatomy(PROGRAM)
    assert result == [
        {"atoms": ["p(1)", "p(2)"], "terms": [], "shown": [],
         "false": ["q(1)", "q(2)", "r"]},
        {"atoms": ["p(1)", "p(2)", "q(1)"], "terms": ["t(1)"], "shown": ["q(1)", "t(1)"],
         "false": ["q(2)", "r"]},
        {"atoms": ["p(1)", "p(2)", "q(1)", "q(2)", "r"], "terms": ["t(1)", "t(2)"],
         "shown": ["q(1)", "q(2)", "t(1)", "t(2)"], "false": []},
        {"atoms": ["p(1)", "p(2)", "q(2)"], "terms": ["t(2)"], "shown": ["q(2)", "t(2)"],
         "false": ["q(1)", "r"]},
    ]


@pytest.mark.task(taskno=1)
def test_los_falsos_solo_incluyen_atomos_que_existen_tras_el_grounding():
    # `b` nunca puede derivarse: gringo lo elimina y no aparece como falso.
    result = anatomy("{a}. c :- b.")
    assert [d["false"] for d in result] == [["a"], []]


@pytest.mark.task(taskno=1)
def test_programa_insatisfacible():
    assert anatomy("a. :- a.") == []


@pytest.mark.task(taskno=2)
def test_cuenta_modelos_con_un_atomo():
    assert count_models_with(PROGRAM, "q(1)") == 2
    assert count_models_with(PROGRAM, "r") == 1
    assert count_models_with(PROGRAM, "p(2)") == 4


@pytest.mark.task(taskno=2)
def test_atomo_inexistente():
    assert count_models_with(PROGRAM, "zzz(7)") == 0


@pytest.mark.task(taskno=2)
def test_un_termino_mostrado_no_es_un_atomo():
    # t(1) se muestra, pero no es un átomo del modelo.
    assert count_models_with(PROGRAM, "t(1)") == 0


@pytest.mark.task(taskno=2)
def test_atomo_con_cadena():
    assert count_models_with('{name("Ada")}.', 'name("Ada")') == 1


@pytest.mark.task(taskno=3)
def test_tabla_de_verdad_simple():
    assert truth_table("{a}. b :- not a.", ["a", "b"]) == [(False, True), (True, False)]


@pytest.mark.task(taskno=3)
def test_tabla_de_verdad_con_negacion():
    assert truth_table("{a}. b :- not a.", ["not a", "b", "not b"]) == [
        (False, False, True),
        (True, True, False),
    ]


@pytest.mark.task(taskno=3)
def test_hechos_y_atomos_inexistentes():
    rows = truth_table("f. {a}.", ["f", "ghost", "not ghost", "not f"])
    assert rows == [(True, False, True, False), (True, False, True, False)]


@pytest.mark.task(taskno=4)
def test_consecuencias_valientes():
    program = "1 { a; b; c } 2. :- a, c. d :- a. d :- b."
    assert consequences(program, "brave") == ["a", "b", "c", "d"]


@pytest.mark.task(taskno=4)
def test_consecuencias_prudentes():
    program = "1 { a; b } 2. c. d :- a. d :- b."
    assert consequences(program, "cautious") == ["c", "d"]


@pytest.mark.task(taskno=4)
def test_prudentes_pueden_ser_vacias():
    assert consequences("1 { a; b } 1.", "cautious") == []


@pytest.mark.task(taskno=4)
def test_consecuencias_respetan_show():
    program = "1 { a; b } 1. c. #show a/0. #show c/0."
    assert consequences(program, "brave") == ["a", "c"]


@pytest.mark.task(taskno=4)
def test_consecuencias_de_insatisfacible():
    assert consequences("a. :- a.", "brave") is None
    assert consequences("a. :- a.", "cautious") is None


@pytest.mark.task(taskno=4)
def test_tipo_desconocido():
    with pytest.raises(ValueError):
        consequences("a.", "optimistic")


@pytest.mark.task(taskno=5)
def test_numeros_consecutivos():
    meta = model_metadata("{a; b; c}.")
    assert [m["number"] for m in meta] == list(range(1, 9))
    assert {m["type"] for m in meta} == {"StableModel"}
    assert {m["thread_id"] for m in meta} == {0}


@pytest.mark.task(taskno=5)
def test_varios_hilos():
    meta = model_metadata("{a; b; c; d; e}.", threads=3)
    assert [m["number"] for m in meta] == list(range(1, 33))
    assert {m["thread_id"] for m in meta} <= {0, 1, 2}
    assert set(meta[0]) == {"number", "thread_id", "type"}
