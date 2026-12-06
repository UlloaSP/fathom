import clingo
import pytest

from clingo_app import SubsetApp, run


@pytest.fixture
def items(tmp_path):
    path = tmp_path / "items.lp"
    path.write_text("item(a;b;c).\n")
    return str(path)


def subsets(names, lo=0, hi=None):
    from itertools import combinations
    hi = len(names) if hi is None else hi
    return sorted(sorted(f"selected({x})" for x in combo)
                  for k in range(lo, hi + 1) for combo in combinations(names, k))


# --- Tarea 1 ---------------------------------------------------------------

@pytest.mark.task(taskno=1)
def test_enumera_todos_los_subconjuntos(items, capfd):
    code, app = run([items, "0"])
    capfd.readouterr()
    assert code == 30  # SAT y búsqueda agotada
    assert sorted(app.models) == subsets("abc")


@pytest.mark.task(taskno=1)
def test_sin_numero_de_modelos_para_en_el_primero(items, capfd):
    code, app = run([items])
    capfd.readouterr()
    assert code == 10  # SAT, pero quedaban modelos por explorar
    assert len(app.models) == 1


@pytest.mark.task(taskno=1)
def test_cabecera_con_nombre_y_version(items, capfd):
    run([items])
    out = capfd.readouterr().out
    assert out.startswith("subconjuntos version 1.0")
    assert "Answer: 1" in out


@pytest.mark.task(taskno=1)
def test_insatisfacible_devuelve_20(tmp_path, capfd):
    path = tmp_path / "unsat.lp"
    path.write_text("item(a). :- not selected(a). :- selected(a).\n")
    code, app = run([str(path), "0"])
    out = capfd.readouterr().out
    assert code == 20
    assert app.models == []
    assert "UNSATISFIABLE" in out


@pytest.mark.task(taskno=1)
def test_varios_ficheros(tmp_path, capfd):
    first = tmp_path / "a.lp"
    second = tmp_path / "b.lp"
    first.write_text("item(x).\n")
    second.write_text("item(y).\n")
    code, app = run([str(first), str(second), "0"])
    capfd.readouterr()
    assert sorted(app.models) == subsets("xy")


# --- Tarea 2 ---------------------------------------------------------------

@pytest.mark.task(taskno=2)
def test_max_size(items, capfd):
    code, app = run([items, "0", "--max-size=1"])
    capfd.readouterr()
    assert app.max_size == 1
    assert sorted(app.models) == subsets("abc", hi=1)


@pytest.mark.task(taskno=2)
def test_min_size(items, capfd):
    code, app = run([items, "0", "--min-size=2"])
    capfd.readouterr()
    assert app.min_size == 2
    assert sorted(app.models) == subsets("abc", lo=2)


@pytest.mark.task(taskno=2)
def test_flag_desactivado_por_defecto(items, capfd):
    code, app = run([items])
    capfd.readouterr()
    assert app.show_size.flag is False
    assert app.min_size == 0 and app.max_size is None


@pytest.mark.task(taskno=2)
def test_flag_activado(items, capfd):
    code, app = run([items, "--show-size"])
    capfd.readouterr()
    assert app.show_size.flag is True


@pytest.mark.task(taskno=2)
@pytest.mark.parametrize("bad", ["--max-size=dos", "--max-size=-1", "--min-size=x"])
def test_valor_invalido_aborta(items, capfd, bad):
    code, app = run([items, "0", bad])
    err = capfd.readouterr().err
    assert code not in (10, 20, 30)
    assert app.models == []
    assert "ERROR" in err


@pytest.mark.task(taskno=2)
def test_opciones_en_la_ayuda(capfd):
    run(["--help"])
    out = capfd.readouterr().out
    assert "--max-size" in out and "--min-size" in out
    # Los flags aparecen como --[no-]show-size: clingo añade la forma negativa.
    assert "show-size" in out


# --- Tarea 3 ---------------------------------------------------------------

@pytest.mark.task(taskno=3)
def test_min_mayor_que_max_no_resuelve(items, capfd):
    code, app = run([items, "0", "--min-size=3", "--max-size=1"])
    err = capfd.readouterr().err
    assert app.models == []
    assert code not in (10, 20, 30)
    assert "ERROR" in err


@pytest.mark.task(taskno=3)
def test_min_igual_a_max_es_valido(items, capfd):
    code, app = run([items, "0", "--min-size=2", "--max-size=2"])
    capfd.readouterr()
    assert code == 30
    assert sorted(app.models) == subsets("abc", lo=2, hi=2)


# --- Tarea 4 ---------------------------------------------------------------

def answers(out):
    """Devuelve, por cada "Answer: N", las líneas que siguen hasta la próxima cabecera."""
    blocks, current = [], None
    for line in out.splitlines():
        if line.startswith("Answer:"):
            current = []
            blocks.append(current)
        elif line in ("SATISFIABLE", "UNSATISFIABLE", "UNKNOWN", "OPTIMUM FOUND"):
            current = None
        elif current is not None:
            current.append(line)
    return blocks


@pytest.mark.task(taskno=4)
def test_imprime_el_modelo_tras_cada_cabecera(items, capfd):
    run([items, "0"])
    blocks = answers(capfd.readouterr().out)
    assert len(blocks) == 8
    printed = sorted(sorted(b[0].split()) for b in blocks)
    assert printed == subsets("abc")


@pytest.mark.task(taskno=4)
def test_show_size_va_justo_despues_del_modelo(items, capfd):
    run([items, "0", "--show-size"])
    blocks = answers(capfd.readouterr().out)
    assert len(blocks) == 8
    for block in blocks:
        atoms = block[0].split()
        assert block[1] == f"elementos: {len(atoms)}"


@pytest.mark.task(taskno=4)
def test_sin_flag_no_hay_tamano(items, capfd):
    run([items, "0"])
    assert "elementos:" not in capfd.readouterr().out


# --- Tarea 5 ---------------------------------------------------------------

@pytest.mark.task(taskno=5)
def test_logger_captura_avisos(tmp_path, capfd):
    path = tmp_path / "warn.lp"
    path.write_text("item(a). item(b) :- ghost.\n")
    code, app = run([str(path), "0"])
    err = capfd.readouterr().err
    codes = [c for c, _ in app.messages]
    assert clingo.MessageCode.AtomUndefined in codes
    assert "ghost" not in err


@pytest.mark.task(taskno=5)
def test_logger_captura_fichero_inexistente(tmp_path, capfd):
    code, app = run([str(tmp_path / "no-existe.lp")])
    capfd.readouterr()
    assert code == 65
    assert any("no-existe.lp" in text for _, text in app.messages)
