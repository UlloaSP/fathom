import clingo
import pytest

from solver_config import config_tree, consequences, describe, set_options, thread_heuristics


def count_models(ctl, program="{a; b; c}."):
    ctl.add(program)
    ctl.ground()
    found = []
    ctl.solve(on_model=lambda m: found.append(1))
    return len(found)


@pytest.mark.task(taskno=1)
def test_contiene_hojas_conocidas():
    tree = config_tree(clingo.Control())
    for key in ("solve.models", "solve.opt_mode", "solve.enum_mode", "asp.trans_ext", "configuration", "stats"):
        assert key in tree


@pytest.mark.task(taskno=1)
def test_todos_los_valores_son_cadenas_o_none():
    tree = config_tree(clingo.Control())
    assert all(v is None or isinstance(v, str) for v in tree.values())
    assert tree["solve.models"] == "-1"


@pytest.mark.task(taskno=1)
def test_arrays_usan_indices():
    tree = config_tree(clingo.Control(["--parallel-mode=2"]))
    assert "solver.0.heuristic" in tree
    assert "solver.1.heuristic" in tree
    assert "solver.2.heuristic" not in tree
    assert not any(k.startswith("solver.heuristic") for k in tree)


@pytest.mark.task(taskno=1)
def test_hojas_sin_valor_son_none():
    tree = config_tree(clingo.Control())
    assert "tester.configuration" in tree
    assert tree["tester.configuration"] is None


@pytest.mark.task(taskno=1)
def test_refleja_argumentos_del_constructor():
    tree = config_tree(clingo.Control(["0", "--opt-mode=optN"]))
    assert tree["solve.models"] == "0"
    assert tree["solve.opt_mode"] == "optN"


@pytest.mark.task(taskno=2)
def test_describe_hoja_de_subarbol():
    assert describe(clingo.Control(), "solve.models").startswith("Compute at most")


@pytest.mark.task(taskno=2)
def test_describe_hoja_de_la_raiz():
    assert isinstance(describe(clingo.Control(), "stats"), str)


@pytest.mark.task(taskno=2)
def test_describe_dentro_de_un_array():
    text = describe(clingo.Control(["--parallel-mode=2"]), "solver.1.heuristic")
    assert "Vsids" in text


@pytest.mark.task(taskno=2)
@pytest.mark.parametrize("path", ["solve.nope", "nope", "solver.7.heuristic", "solve.models.extra"])
def test_describe_ruta_inexistente(path):
    with pytest.raises(KeyError):
        describe(clingo.Control(), path)


@pytest.mark.task(taskno=3)
def test_set_models_con_entero():
    ctl = clingo.Control()
    set_options(ctl, {"solve.models": 0})
    assert ctl.configuration.solve.models == "0"
    assert count_models(ctl) == 8


@pytest.mark.task(taskno=3)
def test_set_varias_opciones_y_booleanos():
    ctl = clingo.Control()
    set_options(ctl, {"solve.models": "3", "asp.no_ufs_check": True, "solve.opt_mode": "optN"})
    assert ctl.configuration.solve.models == "3"
    assert ctl.configuration.asp.no_ufs_check == "1"
    assert ctl.configuration.solve.opt_mode == "optN"
    set_options(ctl, {"asp.no_ufs_check": False})
    assert ctl.configuration.asp.no_ufs_check == "0"


@pytest.mark.task(taskno=3)
def test_set_en_un_hilo_concreto():
    ctl = clingo.Control(["--parallel-mode=2"])
    set_options(ctl, {"solver.1.heuristic": "berkmin"})
    assert ctl.configuration.solver[1].heuristic.startswith("berkmin")
    assert not ctl.configuration.solver[0].heuristic.startswith("berkmin")


@pytest.mark.task(taskno=3)
def test_valor_invalido_es_valueerror_con_la_ruta():
    with pytest.raises(ValueError, match="solve.models"):
        set_options(clingo.Control(), {"solve.models": "muchos"})


@pytest.mark.task(taskno=3)
def test_ruta_invalida_es_keyerror():
    with pytest.raises(KeyError):
        set_options(clingo.Control(), {"solve.modelos": 0})


@pytest.mark.task(taskno=4)
def test_brave_es_la_union():
    assert consequences("1 { a; b } 1. c. d :- a.", "brave") == ["a", "b", "c", "d"]


@pytest.mark.task(taskno=4)
def test_cautious_es_la_interseccion():
    assert consequences("1 { a; b } 1. c. d :- a.", "cautious") == ["c"]


@pytest.mark.task(taskno=4)
def test_un_solo_modelo_coinciden():
    program = "p(1..3). q(X) :- p(X), X > 1."
    assert consequences(program, "brave") == consequences(program, "cautious")


@pytest.mark.task(taskno=4)
def test_respeta_show():
    program = "{ a; b }. c :- a. c :- not a. #show c/0."
    assert consequences(program, "cautious") == ["c"]


@pytest.mark.task(taskno=4)
def test_errores():
    with pytest.raises(ValueError):
        consequences("a.", "valiente")
    with pytest.raises(ValueError):
        consequences("a. :- a.", "brave")


@pytest.mark.task(taskno=5)
def test_una_heuristica_por_hilo():
    result = thread_heuristics(["berkmin", "vmtf", "vsids"])
    assert len(result) == 3
    assert result[0].startswith("berkmin")
    assert result[1].startswith("vmtf")
    assert result[2].startswith("vsids")


@pytest.mark.task(taskno=5)
def test_un_solo_hilo():
    assert thread_heuristics(["unit"])[0].startswith("unit")
