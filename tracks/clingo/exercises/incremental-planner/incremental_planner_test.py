from collections import Counter

import clingo
import pytest
from clingo import Number

from incremental_planner import Plan, parts_for_step, robot_plan, solve_incremental

# Un contador que debe llegar a `target`: la solución está en t = target.
COUNTER = """
#program base.
target(3).
v(0,0).
#program step(t).
{ inc(t) }.
v(t,N+1) :- v(t-1,N), inc(t).
v(t,N)   :- v(t-1,N), not inc(t).
#program check(t).
#external query(t).
:- query(t), target(N), not v(t,N).
#show inc/1.
"""


@pytest.fixture
def spy(monkeypatch):
    """Registra cada llamada a Control.ground y Control.solve."""
    calls = {"ground": [], "solve": 0}
    real_ground = clingo.Control.ground
    real_solve = clingo.Control.solve

    def ground(self, parts=(("base", ()),), context=None):
        calls["ground"].append([(name, tuple(args)) for name, args in parts])
        return real_ground(self, parts, context)

    def solve(self, *args, **kwargs):
        calls["solve"] += 1
        return real_solve(self, *args, **kwargs)

    monkeypatch.setattr(clingo.Control, "ground", ground)
    monkeypatch.setattr(clingo.Control, "solve", solve)
    return calls


@pytest.mark.task(taskno=1)
def test_partes_del_paso_cero():
    assert parts_for_step(0) == [("base", []), ("check", [Number(0)])]


@pytest.mark.task(taskno=1)
def test_partes_de_un_paso_posterior():
    assert parts_for_step(4) == [("step", [Number(4)]), ("check", [Number(4)])]


@pytest.mark.task(taskno=2)
def test_encuentra_el_horizonte_minimo():
    plan = solve_incremental(COUNTER, 10)
    assert plan == Plan(3, ["inc(1)", "inc(2)", "inc(3)"])


@pytest.mark.task(taskno=2)
def test_devuelve_none_si_no_llega():
    assert solve_incremental(COUNTER, 2) is None


@pytest.mark.task(taskno=2)
def test_meta_en_el_paso_cero():
    program = COUNTER.replace("target(3).", "target(0).")
    assert solve_incremental(program, 5) == Plan(0, [])


@pytest.mark.task(taskno=2)
def test_cada_parte_se_instancia_una_sola_vez(spy):
    solve_incremental(COUNTER, 10)
    grounded = Counter(part for call in spy["ground"] for part in call)
    assert grounded[("base", ())] == 1
    for t in range(1, 4):
        assert grounded[("step", (Number(t),))] == 1
        assert grounded[("check", (Number(t),))] == 1
    assert ("step", (Number(4),)) not in grounded


@pytest.mark.task(taskno=2)
def test_un_solo_control_y_un_solve_por_paso(spy, monkeypatch):
    created = []
    real_init = clingo.Control.__init__

    def init(self, *args, **kwargs):
        created.append(self)
        real_init(self, *args, **kwargs)

    monkeypatch.setattr(clingo.Control, "__init__", init)
    solve_incremental(COUNTER, 10)
    assert len(created) == 1
    assert spy["solve"] == 4


def simulate(moves, width, height, walls, start):
    delta = {"up": (0, 1), "down": (0, -1), "left": (-1, 0), "right": (1, 0)}
    x, y = start
    for m in moves:
        dx, dy = delta[m]
        x, y = x + dx, y + dy
        assert 0 <= x < width and 0 <= y < height, "el robot se sale del tablero"
        assert (x, y) not in walls, "el robot atraviesa una pared"
    return x, y


@pytest.mark.task(taskno=3)
def test_pasillo_recto():
    assert robot_plan(3, 1, [], (0, 0), (2, 0), 10) == ["right", "right"]


@pytest.mark.task(taskno=3)
def test_ya_en_la_meta():
    assert robot_plan(2, 2, [], (1, 1), (1, 1), 5) == []


@pytest.mark.task(taskno=3)
def test_rodea_una_pared():
    walls = {(1, 0), (1, 1)}
    plan = robot_plan(3, 3, walls, (0, 0), (2, 0), 10)
    assert plan == ["up", "up", "right", "right", "down", "down"]


@pytest.mark.task(taskno=3)
def test_plan_valido_y_minimo_en_tablero_abierto():
    plan = robot_plan(4, 4, [], (0, 0), (3, 2), 10)
    assert len(plan) == 5
    assert simulate(plan, 4, 4, set(), (0, 0)) == (3, 2)


@pytest.mark.task(taskno=3)
def test_meta_inalcanzable():
    walls = {(1, 0), (1, 1), (1, 2)}
    assert robot_plan(3, 3, walls, (0, 0), (2, 0), 8) is None


@pytest.mark.task(taskno=4)
def test_min_horizon_fuerza_planes_mas_largos():
    # En el contador, con horizonte 5 hay que subir 3 veces y quedarse quieto 2.
    plan = solve_incremental(COUNTER, 10, min_horizon=5)
    assert plan.horizon == 5
    assert len(plan.atoms) == 3


@pytest.mark.task(taskno=4)
def test_min_horizon_no_resuelve_los_pasos_previos(spy):
    solve_incremental(COUNTER, 10, min_horizon=5)
    assert spy["solve"] == 1
    grounded = Counter(part for call in spy["ground"] for part in call)
    assert all(count == 1 for count in grounded.values())
    assert grounded[("step", (Number(5),))] == 1


@pytest.mark.task(taskno=4)
def test_min_horizon_mayor_que_max():
    assert solve_incremental(COUNTER, 3, min_horizon=4) is None
