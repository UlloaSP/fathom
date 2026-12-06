import itertools
import time

import pytest

from solve_handle import find_first, first_n_models, interrupt_after, iter_models, solve_with_timeout

# 13 palomas en 12 agujeros: insatisfacible, pero clasp tarda muchísimo en demostrarlo.
PIGEONS = """
pigeon(1..13). hole(1..12).
1 { in(P,H) : hole(H) } 1 :- pigeon(P).
:- in(P,H), in(Q,H), P < Q.
"""

# 2^40 modelos: imposible enumerarlos todos.
HUGE = "{ a(1..40) }."

ALL_ABC = [[], ["a"], ["a", "b"], ["a", "b", "c"], ["a", "c"], ["b"], ["b", "c"], ["c"]]


@pytest.mark.task(taskno=1)
def test_primeros_dos():
    models = first_n_models("{a; b; c}.", 2)
    assert len(models) == 2
    assert models[0] != models[1]
    assert all(m in ALL_ABC for m in models)


@pytest.mark.task(taskno=1)
def test_pedir_mas_de_los_que_hay():
    assert sorted(first_n_models("{a; b; c}.", 100)) == ALL_ABC


@pytest.mark.task(taskno=1)
def test_cero_modelos():
    assert first_n_models("{a}.", 0) == []


@pytest.mark.task(taskno=1)
def test_no_enumera_de_mas():
    start = time.perf_counter()
    models = first_n_models(HUGE, 3)
    assert len(models) == 3
    assert time.perf_counter() - start < 10


@pytest.mark.task(taskno=1)
def test_insatisfacible():
    assert first_n_models("a. :- a.", 5) == []


@pytest.mark.task(taskno=2)
def test_encuentra_y_para():
    model, exhausted = find_first("1 { p(1..5) } 1.", lambda atoms: "p(4)" in atoms)
    assert model == ["p(4)"]
    assert exhausted is False


@pytest.mark.task(taskno=2)
def test_ninguno_cumple():
    model, exhausted = find_first("1 { p(1..5) } 1.", lambda atoms: "p(9)" in atoms)
    assert model is None
    assert exhausted is True


@pytest.mark.task(taskno=2)
def test_el_predicado_recibe_listas_ordenadas():
    seen = []

    def spy(atoms):
        seen.append(atoms)
        return False

    find_first("{b; a}.", spy)
    assert all(atoms == sorted(atoms) for atoms in seen)
    assert sorted(seen) == [[], ["a"], ["a", "b"], ["b"]]


@pytest.mark.task(taskno=2)
def test_para_aunque_haya_muchisimos():
    model, exhausted = find_first(HUGE, lambda atoms: len(atoms) >= 1)
    assert model is not None and exhausted is False


@pytest.mark.task(taskno=3)
def test_timeout_sat():
    assert solve_with_timeout("{a}. :- not a.", 30) == "SAT"


@pytest.mark.task(taskno=3)
def test_timeout_unsat():
    assert solve_with_timeout("a. :- a.", 30) == "UNSAT"


@pytest.mark.task(taskno=3)
def test_timeout_agotado():
    start = time.perf_counter()
    assert solve_with_timeout(PIGEONS, 0.3) == "UNKNOWN"
    assert time.perf_counter() - start < 10


@pytest.mark.task(taskno=4)
def test_generador_completo():
    assert sorted(iter_models("{a; b; c}.")) == ALL_ABC


@pytest.mark.task(taskno=4)
def test_generador_perezoso():
    gen = iter_models(HUGE)
    start = time.perf_counter()
    first = list(itertools.islice(gen, 4))
    assert len(first) == 4
    assert time.perf_counter() - start < 10
    gen.close()


@pytest.mark.task(taskno=4)
def test_es_un_generador():
    gen = iter_models("a.")
    assert iter(gen) is gen
    assert next(gen) == ["a"]
    with pytest.raises(StopIteration):
        next(gen)


@pytest.mark.task(taskno=4)
def test_abandonar_el_generador_no_rompe_nada():
    for _ in range(20):
        gen = iter_models(HUGE)
        next(gen)
        gen.close()
    assert sorted(iter_models("{x}.")) == [[], ["x"]]


@pytest.mark.task(taskno=5)
def test_interrumpe_problema_dificil():
    start = time.perf_counter()
    assert interrupt_after(PIGEONS, 0.3) == {"result": "UNKNOWN", "interrupted": True}
    assert time.perf_counter() - start < 10


@pytest.mark.task(taskno=5)
def test_problema_facil_no_se_interrumpe():
    assert interrupt_after("{a}. :- not a.", 30) == {"result": "SAT", "interrupted": False}
    assert interrupt_after("a. :- a.", 30) == {"result": "UNSAT", "interrupted": False}


@pytest.mark.task(taskno=5)
def test_el_temporizador_no_sobrevive():
    import threading

    before = threading.active_count()
    interrupt_after("a.", 30)
    time.sleep(0.05)
    assert threading.active_count() <= before
