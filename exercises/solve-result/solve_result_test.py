import pytest

from solve_result import count_models, event_log, has_more_than, solve_status

THREE_CHOICES = "{a; b; c}."  # 8 modelos


@pytest.mark.task(taskno=1)
def test_cuenta_todos_los_modelos():
    assert count_models(THREE_CHOICES) == 8


@pytest.mark.task(taskno=1)
def test_respeta_el_limite():
    assert count_models(THREE_CHOICES, limit=3) == 3


@pytest.mark.task(taskno=1)
def test_limite_mayor_que_el_total():
    assert count_models(THREE_CHOICES, limit=100) == 8


@pytest.mark.task(taskno=1)
def test_insatisfacible_tiene_cero_modelos():
    assert count_models("a :- not a.") == 0


@pytest.mark.task(taskno=1)
def test_programa_vacio_tiene_un_modelo():
    assert count_models("") == 1


@pytest.mark.task(taskno=2)
def test_mas_que_cero_es_satisfacible():
    assert has_more_than("a.", 0) is True
    assert has_more_than("a. :- a.", 0) is False


@pytest.mark.task(taskno=2)
def test_exactamente_n_no_es_mas_que_n():
    assert has_more_than(THREE_CHOICES, 8) is False


@pytest.mark.task(taskno=2)
def test_n_mas_uno_si_es_mas_que_n():
    assert has_more_than(THREE_CHOICES, 7) is True


@pytest.mark.task(taskno=2)
def test_frontera_con_un_unico_modelo():
    assert has_more_than("p(1..5).", 1) is False
    assert has_more_than("{a}.", 1) is True


@pytest.mark.task(taskno=3)
def test_satisfacible_y_agotado():
    assert solve_status("{a}.") == {"satisfiable": True, "exhausted": True, "interrupted": False, "models": 2}


@pytest.mark.task(taskno=3)
def test_insatisfacible_siempre_agota():
    assert solve_status("a :- not a.") == {"satisfiable": False, "exhausted": True, "interrupted": False, "models": 0}


@pytest.mark.task(taskno=3)
def test_limite_alcanzado_no_agota():
    assert solve_status(THREE_CHOICES, limit=2) == {
        "satisfiable": True, "exhausted": False, "interrupted": False, "models": 2,
    }


@pytest.mark.task(taskno=3)
def test_limite_igual_al_total_tampoco_agota():
    status = solve_status("{a}.", limit=2)
    assert status["models"] == 2
    assert status["exhausted"] is False


@pytest.mark.task(taskno=3)
def test_interrupcion_previa_da_desconocido():
    assert solve_status(THREE_CHOICES, interrupt=True) == {
        "satisfiable": None, "exhausted": False, "interrupted": True, "models": 0,
    }


@pytest.mark.task(taskno=3)
def test_satisfiable_es_un_bool_de_verdad():
    assert solve_status("a.")["satisfiable"] is True


@pytest.mark.task(taskno=4)
def test_orden_de_eventos_al_enumerar_todo():
    assert event_log("{a; b}.") == ["model 1", "model 2", "model 3", "model 4", "finish SAT", "last 4"]


@pytest.mark.task(taskno=4)
def test_eventos_con_limite():
    assert event_log(THREE_CHOICES, limit=2) == ["model 1", "model 2", "finish SAT", "last 2"]


@pytest.mark.task(taskno=4)
def test_insatisfacible_solo_avisa_del_final():
    assert event_log("a :- not a.") == ["finish UNSAT"]
