import pytest

from externals import Switchboard, literal_models, scenario_models

WEATHER = """
#external rain.
#external sun.
wet :- rain.
warm :- sun.
"""


@pytest.mark.task(taskno=1)
def test_valor_por_defecto_es_falso():
    assert scenario_models(WEATHER, [{}]) == [[[]]]


@pytest.mark.task(taskno=1)
def test_asignar_verdadero():
    assert scenario_models(WEATHER, [{"rain": True}]) == [[["rain", "wet"]]]


@pytest.mark.task(taskno=1)
def test_libre_produce_ambos_mundos():
    assert scenario_models(WEATHER, [{"rain": None}]) == [[[], ["rain", "wet"]]]


@pytest.mark.task(taskno=1)
def test_asignaciones_se_acumulan():
    result = scenario_models(WEATHER, [{"rain": True}, {"sun": True}, {"rain": False}])
    assert result == [
        [["rain", "wet"]],
        [["rain", "sun", "warm", "wet"]],
        [["sun", "warm"]],
    ]


@pytest.mark.task(taskno=1)
def test_externos_con_argumentos_y_condicion():
    program = "p(1..3). #external q(X) : p(X), X > 1. r(X) :- q(X)."
    result = scenario_models(program, [{"q(2)": True}, {"q(1)": True}])
    # q(1) no existe como externo: asignarlo no hace nada.
    expected = [["p(1)", "p(2)", "p(3)", "q(2)", "r(2)"]]
    assert result == [expected, expected]


@pytest.mark.task(taskno=1)
def test_valores_por_defecto_en_la_directiva():
    program = "#external a. [true] #external b. [free] #external c. [false]"
    assert scenario_models(program, [{}]) == [[["a"], ["a", "b"]]]


@pytest.mark.task(taskno=2)
def test_release_deja_el_atomo_falso_para_siempre():
    result = scenario_models(WEATHER, [{"rain": True}, {"rain": "release"}, {"rain": True}])
    assert result == [[["rain", "wet"]], [[]], [[]]]


@pytest.mark.task(taskno=2)
def test_release_de_un_libre():
    result = scenario_models(WEATHER, [{"rain": None, "sun": None}, {"sun": "release"}])
    assert result[1] == [[], ["rain", "wet"]]


@pytest.mark.task(taskno=2)
def test_valor_no_valido():
    with pytest.raises(ValueError):
        scenario_models(WEATHER, [{"rain": "maybe"}])


@pytest.mark.task(taskno=3)
def test_literal_positivo():
    assert literal_models(WEATHER, "rain", negate=False) == [["rain", "wet"]]


@pytest.mark.task(taskno=3)
def test_literal_negado_invierte_el_valor():
    program = "#external rain. [true] wet :- rain."
    assert literal_models(program, "rain", negate=True) == [[]]


@pytest.mark.task(taskno=3)
def test_literal_de_algo_que_no_es_externo():
    with pytest.raises(KeyError):
        literal_models("a. #external b.", "a", negate=False)
    with pytest.raises(KeyError):
        literal_models("#external b.", "zzz", negate=False)


LIGHTS = """
#external light(1..2).
on(X) :- light(X).
#program fix(x).
light(x).
"""


@pytest.mark.task(taskno=4)
def test_switchboard_lista_externos():
    sb = Switchboard(LIGHTS)
    assert sb.externals() == ["light(1)", "light(2)"]
    assert sb.models() == [[]]


@pytest.mark.task(taskno=4)
def test_switchboard_set():
    sb = Switchboard(LIGHTS)
    assert sb.set("light(2)", True) is True
    assert sb.models() == [["light(2)", "on(2)"]]
    assert sb.set("on(1)", True) is False
    assert sb.set("nada", True) is False


@pytest.mark.task(taskno=4)
def test_switchboard_definir_un_externo_lo_cierra():
    sb = Switchboard(LIGHTS)
    sb.add_part("fix", 1)
    assert sb.externals() == ["light(2)"]
    assert sb.set("light(1)", False) is False
    assert sb.models() == [["light(1)", "on(1)"]]


@pytest.mark.task(taskno=4)
def test_switchboard_release_lo_saca_de_la_lista():
    sb = Switchboard(LIGHTS)
    sb.set("light(1)", None)
    assert sb.models() == [[], ["light(1)", "on(1)"]]
    assert sb.set("light(1)", "release") is True
    assert sb.externals() == ["light(2)"]
    assert sb.models() == [[]]
