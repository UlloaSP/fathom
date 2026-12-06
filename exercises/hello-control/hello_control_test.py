import pytest

from hello_control import all_atoms, answer_sets, answer_sets_from_files, first_answer_set


@pytest.mark.task(taskno=1)
def test_un_solo_hecho():
    assert answer_sets("a.") == [["a"]]


@pytest.mark.task(taskno=1)
def test_eleccion_produce_varios_modelos():
    assert answer_sets("{a}.") == [[], ["a"]]


@pytest.mark.task(taskno=1)
def test_modelos_y_atomos_ordenados():
    program = "1 { color(red); color(green); color(blue) } 1."
    assert answer_sets(program) == [["color(blue)"], ["color(green)"], ["color(red)"]]


@pytest.mark.task(taskno=1)
def test_respeta_show():
    program = "p(1..3). q(X) :- p(X), X > 1. #show q/1."
    assert answer_sets(program) == [["q(2)", "q(3)"]]


@pytest.mark.task(taskno=1)
def test_programa_insatisfacible():
    assert answer_sets("a :- not a.") == []


@pytest.mark.task(taskno=1)
def test_programa_vacio_tiene_un_modelo_vacio():
    assert answer_sets("") == [[]]


@pytest.mark.task(taskno=1)
def test_error_de_sintaxis_lanza_runtimeerror():
    with pytest.raises(RuntimeError) as exc:
        answer_sets("a :- b,, .")
    # NotImplementedError hereda de RuntimeError: sin esta comprobación,
    # la plantilla sin tocar pasaría el test.
    assert not isinstance(exc.value, NotImplementedError)


@pytest.mark.task(taskno=2)
def test_primer_modelo_de_programa_determinista():
    assert first_answer_set("p(1..3).") == ["p(1)", "p(2)", "p(3)"]


@pytest.mark.task(taskno=2)
def test_primer_modelo_es_uno_de_los_posibles():
    result = first_answer_set("1 { x; y } 1.")
    assert result in (["x"], ["y"])


@pytest.mark.task(taskno=2)
def test_primer_modelo_de_insatisfacible_es_none():
    assert first_answer_set("a. :- a.") is None


@pytest.mark.task(taskno=2)
def test_modelo_vacio_no_es_none():
    assert first_answer_set("{a}. :- a.") == []


@pytest.mark.task(taskno=3)
def test_programa_repartido_en_dos_ficheros(tmp_path):
    facts = tmp_path / "facts.lp"
    rules = tmp_path / "rules.lp"
    facts.write_text("edge(1,2). edge(2,3).\n")
    rules.write_text("path(X,Y) :- edge(X,Y).\npath(X,Z) :- path(X,Y), edge(Y,Z).\n#show path/2.\n")
    assert answer_sets_from_files([str(facts), str(rules)]) == [["path(1,2)", "path(1,3)", "path(2,3)"]]


@pytest.mark.task(taskno=3)
def test_acepta_objetos_path(tmp_path):
    f = tmp_path / "choice.lp"
    f.write_text("{a}.\n")
    assert answer_sets_from_files([f]) == [[], ["a"]]


@pytest.mark.task(taskno=3)
def test_fichero_inexistente_lanza_runtimeerror(tmp_path):
    with pytest.raises(RuntimeError) as exc:
        answer_sets_from_files([str(tmp_path / "no-existe.lp")])
    # NotImplementedError hereda de RuntimeError: sin esta comprobación,
    # la plantilla sin tocar pasaría el test.
    assert not isinstance(exc.value, NotImplementedError)


@pytest.mark.task(taskno=4)
def test_all_atoms_ignora_show():
    program = "p(1..2). q(X) :- p(X). #show q/1."
    assert all_atoms(program) == [["p(1)", "p(2)", "q(1)", "q(2)"]]


@pytest.mark.task(taskno=4)
def test_all_atoms_no_incluye_terminos_de_show():
    # `#show 42.` añade un término a la salida, pero no es un átomo.
    assert all_atoms("a. #show 42.") == [["a"]]
    # Un `#show termino.` no oculta nada: los átomos siguen visibles...
    assert answer_sets("a. #show 42.") == [["42", "a"]]
    # ...salvo que añadas `#show.`, que oculta todos los átomos.
    assert answer_sets("a. #show. #show 42.") == [["42"]]
