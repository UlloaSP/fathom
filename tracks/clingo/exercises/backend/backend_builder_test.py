import pytest

from backend_builder import at_least, cheapest, choose_subsets, forbid, reachable


@pytest.mark.task(taskno=1)
def test_dos_atomos():
    assert choose_subsets(["a", "b"]) == [[], ["a"], ["a", "b"], ["b"]]


@pytest.mark.task(taskno=1)
def test_atomos_con_argumentos():
    assert choose_subsets(["p(1)", "q(\"x\",2)"]) == [[], ["p(1)"], ["p(1)", 'q("x",2)'], ['q("x",2)']]


@pytest.mark.task(taskno=1)
def test_nombres_repetidos_son_el_mismo_atomo():
    assert choose_subsets(["a", "a"]) == [[], ["a"]]


@pytest.mark.task(taskno=1)
def test_sin_atomos():
    assert choose_subsets([]) == [[]]


@pytest.mark.task(taskno=2)
def test_cadena():
    assert reachable([(1, 2), (2, 3), (4, 5)], 1) == [1, 2, 3]


@pytest.mark.task(taskno=2)
def test_ciclo():
    assert reachable([(1, 2), (2, 1), (2, 3), (3, 3)], 2) == [1, 2, 3]


@pytest.mark.task(taskno=2)
def test_ciclo_inalcanzable_no_se_sostiene_solo():
    # reach(5) y reach(6) se apoyan mutuamente, pero nada los funda.
    assert reachable([(5, 6), (6, 5), (1, 2)], 1) == [1, 2]


@pytest.mark.task(taskno=2)
def test_sin_aristas():
    assert reachable([], 7) == [7]


@pytest.mark.task(taskno=3)
def test_al_menos_dos_de_tres():
    assert at_least(["a", "b", "c"], 2) == [["a", "b"], ["a", "b", "c"], ["a", "c"], ["b", "c"]]


@pytest.mark.task(taskno=3)
def test_el_auxiliar_no_aparece():
    for model in at_least(["x", "y"], 1):
        assert set(model) <= {"x", "y"}


@pytest.mark.task(taskno=3)
def test_k_cero_es_cualquier_subconjunto():
    assert len(at_least(["a", "b", "c"], 0)) == 8


@pytest.mark.task(taskno=3)
def test_k_imposible():
    assert at_least(["a", "b"], 3) == []


@pytest.mark.task(taskno=4)
def test_los_dos_mas_baratos():
    assert cheapest({"tren": 30, "bus": 10, "avion": 90, "coche": 25}, 2) == (["bus", "coche"], 35)


@pytest.mark.task(taskno=4)
def test_k_cero_no_elige_nada():
    assert cheapest({"a": 5, "b": 1}, 0) == ([], 0)


@pytest.mark.task(taskno=4)
def test_imposible():
    with pytest.raises(ValueError):
        cheapest({"a": 1}, 2)


@pytest.mark.task(taskno=5)
def test_prohibir_un_atomo_de_eleccion():
    assert forbid("{a; b}.", ["a"]) == [[], ["b"]]


@pytest.mark.task(taskno=5)
def test_prohibir_un_atomo_derivado():
    program = "{a; b}. c :- a. c :- b."
    assert forbid(program, ["c"]) == [[]]


@pytest.mark.task(taskno=5)
def test_prohibir_un_atomo_inexistente_no_hace_nada():
    assert forbid("{a}.", ["zzz", "p(42)"]) == [[], ["a"]]


@pytest.mark.task(taskno=5)
def test_prohibir_un_hecho_vuelve_insatisfacible():
    assert forbid("p(1..2). {q}.", ["p(2)"]) == []


@pytest.mark.task(taskno=5)
def test_atomos_con_argumentos_y_show():
    program = "n(1..3). {sel(X) : n(X)} 2. #show sel/1."
    models = forbid(program, ["sel(2)"])
    assert ["sel(1)", "sel(3)"] in models
    assert all("sel(2)" not in m for m in models)
    assert len(models) == 4
