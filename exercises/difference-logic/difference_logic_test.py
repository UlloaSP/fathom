import itertools

import clingo
import pytest

from difference_logic import THEORY, DifferenceLogic, negative_cycle, parse_diff, solve_dl


_alive = []  # los TheoryAtom apuntan dentro del Control: hay que mantenerlo vivo


def theory_atoms(program):
    ctl = clingo.Control()
    ctl.add(THEORY)
    ctl.add(program)
    ctl.ground()
    _alive.append(ctl)
    return sorted(ctl.theory_atoms, key=str)


def satisfies(values, x, y, c):
    return values[x] - values[y] <= c


# --- Tarea 1 ---------------------------------------------------------------

@pytest.mark.task(taskno=1)
def test_parse_constante_positiva():
    (atom,) = theory_atoms("&diff{ a - b } <= 4.")
    assert parse_diff(atom) == ("a", "b", 4)


@pytest.mark.task(taskno=1)
def test_parse_constante_negativa():
    (atom,) = theory_atoms("&diff{ start(t1) - start(t2) } <= -3.")
    assert parse_diff(atom) == ("start(t1)", "start(t2)", -3)


@pytest.mark.task(taskno=1)
def test_parse_cero():
    (atom,) = theory_atoms("&diff{ x - zero } <= 0.")
    assert parse_diff(atom) == ("x", "zero", 0)


@pytest.mark.task(taskno=1)
def test_parse_atomos_instanciados_por_regla():
    atoms = theory_atoms("task(1..2). &diff{ s(T) - e(T) } <= -T :- task(T).")
    assert sorted(parse_diff(a) for a in atoms) == [("s(1)", "e(1)", -1), ("s(2)", "e(2)", -2)]


@pytest.mark.task(taskno=1)
def test_parse_rechaza_formas_no_soportadas():
    (atom,) = theory_atoms("&diff{ x } <= 3.")
    with pytest.raises(ValueError):
        parse_diff(atom)


# --- Tarea 2 ---------------------------------------------------------------

@pytest.mark.task(taskno=2)
def test_sin_aristas():
    cycle, dist = negative_cycle([])
    assert cycle is None and dist == {}


@pytest.mark.task(taskno=2)
def test_grafo_consistente_da_distancias_validas():
    edges = [("a", "b", 3, 1), ("b", "c", -2, 2), ("a", "c", 5, 3)]
    cycle, dist = negative_cycle(edges)
    assert cycle is None
    for u, v, w, _ in edges:
        assert dist[v] <= dist[u] + w


@pytest.mark.task(taskno=2)
def test_ciclo_cero_no_es_negativo():
    cycle, _ = negative_cycle([("a", "b", 2, "x"), ("b", "a", -2, "y")])
    assert cycle is None


@pytest.mark.task(taskno=2)
def test_ciclo_negativo_simple():
    cycle, _ = negative_cycle([("a", "b", 1, "x"), ("b", "a", -2, "y")])
    assert sorted(cycle) == ["x", "y"]


@pytest.mark.task(taskno=2)
def test_ciclo_negativo_con_aristas_ajenas():
    edges = [("s", "a", 0, "ajena1"), ("a", "b", 1, "ab"), ("b", "c", 1, "bc"),
             ("c", "a", -3, "ca"), ("c", "t", 7, "ajena2")]
    cycle, _ = negative_cycle(edges)
    assert sorted(cycle) == ["ab", "bc", "ca"]
    total = sum(w for u, v, w, tag in edges if tag in cycle)
    assert total < 0


@pytest.mark.task(taskno=2)
def test_autolazo_negativo():
    cycle, _ = negative_cycle([("a", "a", -1, "loop")])
    assert cycle == ["loop"]


# --- Tarea 3 ---------------------------------------------------------------

def models_with_prop(program, threads=1):
    ctl = clingo.Control(["0"] + ([f"--parallel-mode={threads}"] if threads > 1 else []))
    prop = DifferenceLogic()
    ctl.register_propagator(prop)
    ctl.add(THEORY)
    ctl.add(program)
    ctl.ground()
    found = []
    ctl.solve(on_model=lambda m: found.append((sorted(map(str, m.symbols(shown=True))), dict(prop.values[m.thread_id]))))
    return found


ORDER = """
1 { before(a,b); before(b,a) } 1.
&diff{ s(a) - s(b) } <= -3 :- before(a,b).
&diff{ s(b) - s(a) } <= -2 :- before(b,a).
"""


@pytest.mark.task(taskno=3)
def test_sin_restricciones_contradictorias_hay_dos_modelos():
    found = models_with_prop(ORDER)
    assert sorted(m for m, _ in found) == [["before(a,b)"], ["before(b,a)"]]


@pytest.mark.task(taskno=3)
def test_un_hecho_elimina_una_rama():
    found = models_with_prop(ORDER + "&diff{ s(a) - s(b) } <= -1.")
    assert [m for m, _ in found] == [["before(a,b)"]]


@pytest.mark.task(taskno=3)
def test_valores_satisfacen_y_empiezan_en_cero():
    found = models_with_prop(ORDER)
    for atoms, values in found:
        assert min(values.values()) == 0
        if atoms == ["before(a,b)"]:
            assert satisfies(values, "s(a)", "s(b)", -3)
        else:
            assert satisfies(values, "s(b)", "s(a)", -2)


@pytest.mark.task(taskno=3)
def test_insatisfacible_por_ciclo():
    program = "&diff{ x - y } <= 1. &diff{ y - z } <= 1. &diff{ z - x } <= -3."
    assert models_with_prop(program) == []


@pytest.mark.task(taskno=3)
@pytest.mark.parametrize("threads", [2, 4])
def test_valores_por_hilo(threads):
    found = models_with_prop(ORDER, threads)
    assert sorted(m for m, _ in found) == [["before(a,b)"], ["before(b,a)"]]
    for atoms, values in found:
        if atoms == ["before(a,b)"]:
            assert satisfies(values, "s(a)", "s(b)", -3)
        else:
            assert satisfies(values, "s(b)", "s(a)", -2)


# --- Tarea 4 ---------------------------------------------------------------

SCHEDULE = """
task(a,3). task(b,2). task(c,4).
deadline(9).
&diff{ zero - s(T) } <= 0 :- task(T,_).
&diff{ s(T) - zero } <= B :- task(T,D), deadline(M), B = M - D.
1 { before(X,Y); before(Y,X) } 1 :- task(X,_), task(Y,_), X < Y.
&diff{ s(X) - s(Y) } <= -D :- before(X,Y), task(X,D).
#show before/2.
"""


@pytest.mark.task(taskno=4)
def test_solve_dl_secuencias_validas():
    results = solve_dl(SCHEDULE)
    # Con una sola máquina y 3 + 2 + 4 = 9 = deadline, cualquier orden total sirve,
    # pero los ciclos (a<b<c<a) quedan descartados por la lógica de diferencias.
    assert len(results) == 6
    durations = {"a": 3, "b": 2, "c": 4}
    for atoms, values in results:
        assert values["zero"] == 0
        order = sorted(durations, key=lambda t: values[f"s({t})"])
        for x, y in itertools.combinations(order, 2):
            assert f"before({min(x, y)},{max(x, y)})" in atoms or f"before({max(x, y)},{min(x, y)})" in atoms
            assert values[f"s({x})"] + durations[x] <= values[f"s({y})"]
        assert all(values[f"s({t})"] + d <= 9 for t, d in durations.items())


@pytest.mark.task(taskno=4)
def test_solve_dl_deadline_imposible():
    assert solve_dl(SCHEDULE.replace("deadline(9)", "deadline(8)")) == []


@pytest.mark.task(taskno=4)
def test_solve_dl_ordenado_por_atomos():
    results = solve_dl(SCHEDULE)
    assert [a for a, _ in results] == sorted(a for a, _ in results)


@pytest.mark.task(taskno=4)
def test_solve_dl_valores_canonicos():
    program = "&diff{ b - a } <= 5. &diff{ a - b } <= -2. &diff{ c - b } <= 0. &diff{ b - c } <= 0."
    ((atoms, values),) = solve_dl(program)
    assert atoms == []
    # Distancias más cortas desde la fuente virtual, desplazadas al mínimo 0.
    assert values == {"a": 0, "b": 2, "c": 2}


@pytest.mark.task(taskno=4)
@pytest.mark.parametrize("threads", [1, 2])
def test_solve_dl_hilos(threads):
    assert [a for a, _ in solve_dl(SCHEDULE, threads)] == [a for a, _ in solve_dl(SCHEDULE)]
