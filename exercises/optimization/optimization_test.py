import pytest

from optimization import all_optimal, cost_trace, knapsack, models_within, optimum

KNAPSACK = """
item(1..6).
w(1,3). w(2,4). w(3,2). w(4,5). w(5,1). w(6,6).
v(1,4). v(2,5). v(3,3). v(4,8). v(5,1). v(6,9).
{ in(I) : item(I) }.
:- #sum { W,I : in(I), w(I,W) } > 10.
#maximize { V,I : in(I), v(I,V) }.
#show in/1.
"""

# Dos niveles: primero minimizar a+b (prioridad 2), después c y "no c" (prioridad 1).
LEVELS = """
{ a; b; c }.
:- not a, not b.
:~ a. [1@2, a]
:~ b. [1@2, b]
:~ c. [3@1]
:~ not c. [1@1]
"""


@pytest.mark.task(taskno=1)
def test_optimo_mochila():
    assert optimum(KNAPSACK) == {"cost": [-15], "atoms": ["in(1)", "in(3)", "in(4)"], "proven": True}


@pytest.mark.task(taskno=1)
def test_optimo_con_prioridades():
    result = optimum(LEVELS)
    assert result["cost"] == [1, 1]
    assert result["atoms"] in (["a"], ["b"])
    assert result["proven"] is True


@pytest.mark.task(taskno=1)
def test_sin_optimizacion():
    assert optimum("a.") == {"cost": [], "atoms": ["a"], "proven": True}


@pytest.mark.task(taskno=1)
def test_insatisfacible():
    assert optimum("a. :- a. #minimize { 1 : a }.") is None


@pytest.mark.task(taskno=2)
def test_todos_los_optimos():
    assert all_optimal(LEVELS) == [["a"], ["b"]]


@pytest.mark.task(taskno=2)
def test_optimo_unico():
    assert all_optimal(KNAPSACK) == [["in(1)", "in(3)", "in(4)"]]


@pytest.mark.task(taskno=2)
def test_empates_en_minimizacion():
    program = "1 { p(1..4) } 2. #minimize { X,Y : p(X), p(Y), X != Y; 10,X : p(X), X > 2 }."
    # Coste 0 solo si se elige un único p con X <= 2.
    assert all_optimal(program) == [["p(1)"], ["p(2)"]]


@pytest.mark.task(taskno=2)
def test_el_primer_optimo_no_se_duplica():
    program = "1 { a; b; c } 1. #minimize { 1,x : a; 1,x : b; 2,x : c }."
    assert all_optimal(program) == [["a"], ["b"]]


@pytest.mark.task(taskno=3)
def test_traza_decreciente():
    trace = cost_trace(KNAPSACK)
    assert trace[-1] == [-15]
    assert all(later < earlier for earlier, later in zip(trace, trace[1:]))


@pytest.mark.task(taskno=3)
def test_traza_lexicografica():
    trace = cost_trace(LEVELS)
    assert trace[-1] == [1, 1]
    assert all(len(c) == 2 for c in trace)
    assert all(later < earlier for earlier, later in zip(trace, trace[1:]))


@pytest.mark.task(taskno=3)
def test_traza_sin_optimizacion():
    assert cost_trace("a.") == [[]]


@pytest.mark.task(taskno=4)
def test_dentro_de_cota():
    assert models_within(LEVELS, [1, 1]) == [["a"], ["b"]]


@pytest.mark.task(taskno=4)
def test_cota_mas_holgada():
    assert models_within(LEVELS, [1, 3]) == [["a"], ["a", "c"], ["b"], ["b", "c"]]


@pytest.mark.task(taskno=4)
def test_cota_imposible():
    assert models_within(KNAPSACK, [-16]) == []


@pytest.mark.task(taskno=4)
def test_cota_en_mochila():
    within = models_within(KNAPSACK, [-14])
    assert ["in(1)", "in(3)", "in(4)"] in within
    assert ["in(1)", "in(5)", "in(6)"] in within
    assert all(len(m) >= 2 for m in within)


@pytest.mark.task(taskno=5)
def test_mochila_basica():
    items = {"tienda": (5, 10), "saco": (3, 6), "hornillo": (2, 5), "libro": (1, 1)}
    assert knapsack(items, 6) == (12, ["hornillo", "libro", "saco"])


@pytest.mark.task(taskno=5)
def test_valores_repetidos_cuentan_todos():
    items = {"a": (1, 5), "b": (1, 5), "c": (1, 5)}
    assert knapsack(items, 3) == (15, ["a", "b", "c"])


@pytest.mark.task(taskno=5)
def test_nada_cabe():
    assert knapsack({"piano": (100, 50)}, 10) == (0, [])


@pytest.mark.task(taskno=5)
def test_nombres_raros():
    items = {"Saco de dormir": (2, 7), "it's": (2, 3)}
    assert knapsack(items, 2) == (7, ["Saco de dormir"])
