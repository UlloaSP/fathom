import pytest

from solver_stats import flatten, solve_report, stats_at_level, track_rounds


@pytest.mark.task(taskno=1)
def test_flatten_mapas_anidados():
    assert flatten({"a": {"b": 1.0, "c": {"d": 2.0}}}) == {"a.b": 1.0, "a.c.d": 2.0}


@pytest.mark.task(taskno=1)
def test_flatten_listas_por_indice():
    assert flatten({"costs": [3.0, 1.0], "x": 0.0}) == {"costs.0": 3.0, "costs.1": 1.0, "x": 0.0}


@pytest.mark.task(taskno=1)
def test_flatten_listas_de_mapas():
    assert flatten({"s": [{"c": 1.0}, {"c": 2.0}]}) == {"s.0.c": 1.0, "s.1.c": 2.0}


@pytest.mark.task(taskno=1)
def test_flatten_contenedores_vacios_desaparecen():
    assert flatten({"costs": [], "m": {}, "v": 5.0}) == {"v": 5.0}


@pytest.mark.task(taskno=1)
def test_flatten_estadisticas_reales():
    stats = stats_or_skip()
    flat = flatten(stats)
    assert flat["summary.models.enumerated"] == 4.0
    assert "problem.lp.rules" in flat
    assert all(isinstance(v, float) for v in flat.values())


def stats_or_skip():
    import clingo

    ctl = clingo.Control(["0"])
    ctl.add("{a; b}.")
    ctl.ground()
    ctl.solve()
    return ctl.statistics


@pytest.mark.task(taskno=2)
def test_report_satisfacible():
    r = solve_report("{a; b; c}. :- a, b.")
    assert r["result"] == "SAT"
    assert r["exhausted"] is True
    assert r["models"] == 6
    assert r["optimal"] == 0
    assert r["costs"] == []


@pytest.mark.task(taskno=2)
def test_report_insatisfacible():
    r = solve_report("a. :- a.")
    assert r["result"] == "UNSAT"
    assert r["models"] == 0


@pytest.mark.task(taskno=2)
def test_report_tipos():
    r = solve_report("{a; b}.")
    for key in ("models", "optimal", "atoms", "rules", "choices", "conflicts"):
        assert type(r[key]) is int, key
    assert type(r["exhausted"]) is bool
    assert r["atoms"] >= 2 and r["rules"] >= 1


@pytest.mark.task(taskno=2)
def test_report_optimizacion():
    r = solve_report("1 { a; b; c } 1. #minimize { 3:a; 1:b; 2:c }.")
    assert r["costs"] == [1]
    assert r["optimal"] >= 1
    assert all(type(c) is int for c in r["costs"])


PROGRAM = "{a; b; c}."


@pytest.mark.task(taskno=3)
def test_nivel_0_sin_accu():
    flat = flatten(stats_at_level(PROGRAM, 0))
    assert not any(k.startswith("accu.") for k in flat)
    assert not any(k.startswith("solving.solvers.extra") for k in flat)


@pytest.mark.task(taskno=3)
def test_nivel_1_anade_accu_y_extra():
    stats = stats_at_level(PROGRAM, 1)
    flat = flatten(stats)
    assert "accu" in stats
    assert any(k.startswith("solving.solvers.extra.") for k in flat)
    assert not any(k.startswith("solving.solver.") for k in flat)


@pytest.mark.task(taskno=3)
def test_nivel_2_anade_un_bloque_por_hilo():
    stats = stats_at_level(PROGRAM, 2, threads=2)
    assert len(stats["solving"]["solver"]) == 2
    assert "choices" in stats["solving"]["solver"][1]
    assert stats["summary"]["concurrency"] == 2.0


@pytest.mark.task(taskno=4)
def test_rondas_sin_suposiciones():
    step, accu = track_rounds("{a; b}.", [[], []])
    assert step == {"models": 4.0}
    assert accu["models"] == 8.0
    assert accu["calls"] == 2.0
    assert accu["per_call"] == [4.0, 4.0]


@pytest.mark.task(taskno=4)
def test_rondas_con_suposiciones():
    step, accu = track_rounds("{a; b; c}.", [["a"], ["a", "b"], []])
    assert step["models"] == 8.0
    assert accu["per_call"] == [4.0, 2.0, 8.0]
    assert accu["models"] == 14.0
    assert accu["calls"] == 3.0


@pytest.mark.task(taskno=4)
def test_ronda_sin_modelos_cuenta_cero():
    step, accu = track_rounds("{a; b}. :- a, b.", [["a"], ["a", "b"]])
    assert step["models"] == 0.0
    assert accu["per_call"] == [1.0, 0.0]
