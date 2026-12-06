import pytest

from ast_parsing import occurrences, rule_variables, signatures, statement_types


@pytest.mark.task(taskno=1)
def test_toda_lista_empieza_con_program_base():
    assert statement_types("a.") == ["Program", "Rule"]


@pytest.mark.task(taskno=1)
def test_programa_vacio_sigue_teniendo_program():
    assert statement_types("") == ["Program"]


@pytest.mark.task(taskno=1)
def test_directivas_y_partes():
    program = "a.\n#show a/0.\n#const n = 3.\n#program step(t).\nb(t).\n#external c."
    assert statement_types(program) == [
        "Program", "Rule", "ShowSignature", "Definition", "Program", "Rule", "External",
    ]


@pytest.mark.task(taskno=1)
def test_los_comentarios_son_sentencias():
    assert statement_types("% uno\na. %* dos *%") == ["Program", "Comment", "Rule", "Comment"]


@pytest.mark.task(taskno=1)
def test_restriccion_y_eleccion_son_reglas():
    assert statement_types(":- a. {b}. #minimize { 1 : b }.") == ["Program", "Rule", "Rule", "Minimize"]


@pytest.mark.task(taskno=2)
def test_posiciones_basicas():
    program = "p(1).\nq(X) :- p(X), r(X)."
    assert occurrences(program, "p") == [(1, 1), (2, 9)]


@pytest.mark.task(taskno=2)
def test_columnas_empiezan_en_uno_y_cuentan_caracteres():
    program = "  a :- not  b.\nb."
    assert occurrences(program, "b") == [(1, 13), (2, 1)]


@pytest.mark.task(taskno=2)
def test_solo_atomos_no_terminos():
    # q(p) y f(p(3)) contienen p como término, pero no como átomo.
    program = "p(1). q(p) :- p(2). f(p(3))."
    assert occurrences(program, "p") == [(1, 1), (1, 15)]


@pytest.mark.task(taskno=2)
def test_atomos_dentro_de_agregados_y_condiciones():
    program = "{ p(X) : d(X) }.\n:- #count { X : p(X) } > 2."
    assert occurrences(program, "p") == [(1, 3), (2, 17)]


@pytest.mark.task(taskno=2)
def test_nombre_inexistente():
    assert occurrences("a. b :- a.", "zzz") == []


@pytest.mark.task(taskno=3)
def test_regla_normal():
    result = signatures("path(X,Y) :- edge(X,Y), not blocked(X).")
    assert result == {"head": {"path/2"}, "body": {"edge/2", "blocked/1"}}


@pytest.mark.task(taskno=3)
def test_hechos_y_restricciones():
    result = signatures("node(1). :- node(X), not color(X,_).")
    assert result == {"head": {"node/1"}, "body": {"node/1", "color/2"}}


@pytest.mark.task(taskno=3)
def test_condicion_de_eleccion_cuenta_como_cuerpo():
    result = signatures("{ assign(X,C) : color(C) } = 1 :- node(X).")
    assert result == {"head": {"assign/2"}, "body": {"color/1", "node/1"}}


@pytest.mark.task(taskno=3)
def test_disyuncion_negacion_clasica_y_agregado_de_cuerpo():
    result = signatures("a; -b :- #sum { W,X : weight(X,W) } > 3.")
    assert result == {"head": {"a/0", "-b/0"}, "body": {"weight/2"}}


@pytest.mark.task(taskno=3)
def test_agregado_en_la_cabeza():
    result = signatures("#count { X : chosen(X) : cand(X) } = 1 :- go.")
    assert result == {"head": {"chosen/1"}, "body": {"cand/1", "go/0"}}


@pytest.mark.task(taskno=3)
def test_pools_y_sentencias_que_no_son_reglas():
    result = signatures("p(1;2,3). #show q/1. #external e. #minimize { 1 : m }.")
    assert result == {"head": {"p/1", "p/2"}, "body": set()}


@pytest.mark.task(taskno=4)
def test_variables_por_regla():
    program = "p(X) :- q(X,Y).\na.\nr(Z) :- s(Z), Z > 1."
    assert rule_variables(program) == [["X", "Y"], [], ["Z"]]


@pytest.mark.task(taskno=4)
def test_ignora_la_variable_anonima():
    assert rule_variables(":- p(_,X), q(X,_).") == [["X"]]


@pytest.mark.task(taskno=4)
def test_variables_en_agregados_y_aritmetica():
    program = "total(S) :- S = #sum { W,I : item(I,W) }, S + T > 0, t(T)."
    assert rule_variables(program) == [["I", "S", "T", "W"]]


@pytest.mark.task(taskno=4)
def test_solo_cuenta_reglas():
    assert rule_variables("#show p(X) : q(X). #external e(Y) : d(Y). a.") == [[]]
