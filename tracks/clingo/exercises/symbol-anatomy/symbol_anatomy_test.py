import math

import pytest
from clingo import Function, Infimum, Number, String, Supremum, Tuple_, parse_term

from symbol_anatomy import Term, kind, sort_like_clingo, to_python, unique


@pytest.mark.task(taskno=1)
@pytest.mark.parametrize(
    "text, expected",
    [
        ("42", "number"),
        ("-7", "number"),
        ('"hola"', "string"),
        ("#inf", "infimum"),
        ("#sup", "supremum"),
        ("a", "constant"),
        ("-a", "constant"),
        ("f(1)", "function"),
        ("-f(1)", "function"),
        ("(1,2)", "tuple"),
        ("(1,)", "tuple"),
        ("()", "tuple"),
    ],
)
def test_kind(text, expected):
    assert kind(parse_term(text)) == expected


@pytest.mark.task(taskno=1)
def test_parentesis_sin_coma_no_es_tupla():
    assert kind(parse_term("(1)")) == "number"


@pytest.mark.task(taskno=2)
def test_atomos_simples():
    assert to_python(Number(3)) == 3
    assert to_python(String("x")) == "x"
    assert to_python(Function("a")) == Term("a", ())


@pytest.mark.task(taskno=2)
def test_numero_es_int_y_cadena_es_str():
    assert type(to_python(Number(-5))) is int
    assert type(to_python(String("5"))) is str


@pytest.mark.task(taskno=2)
def test_infimo_y_supremo():
    assert to_python(Infimum) == -math.inf
    assert to_python(Supremum) == math.inf


@pytest.mark.task(taskno=2)
def test_tuplas_son_tuplas_de_python():
    assert to_python(parse_term("(1,(2,3),())")) == (1, (2, 3), ())


@pytest.mark.task(taskno=2)
def test_funcion_anidada():
    assert to_python(parse_term('edge(n(1),"b",(1,2))')) == Term(
        "edge", (Term("n", (1,)), "b", (1, 2))
    )


@pytest.mark.task(taskno=2)
def test_funciones_negativas():
    assert to_python(parse_term("-a")) == Term("a", (), True)
    assert to_python(parse_term("-f(g(1))")) == Term("f", (Term("g", (1,)),), True)


@pytest.mark.task(taskno=2)
def test_constante_y_cadena_no_se_confunden():
    assert to_python(parse_term("a")) != to_python(parse_term('"a"'))


@pytest.mark.task(taskno=3)
def test_orden_por_tipo():
    terms = ["#sup", '"z"', "f(1)", "a", "10", "#inf"]
    assert sort_like_clingo(terms) == ["#inf", "10", "a", '"z"', "f(1)", "#sup"]


@pytest.mark.task(taskno=3)
def test_numeros_por_valor_no_por_texto():
    assert sort_like_clingo(["10", "9", "-3", "100"]) == ["-3", "9", "10", "100"]


@pytest.mark.task(taskno=3)
def test_las_constantes_van_antes_que_las_cadenas_y_las_funciones_despues():
    assert sort_like_clingo(["f(0)", '"a"', "b"]) == ["b", '"a"', "f(0)"]


@pytest.mark.task(taskno=3)
def test_negativas_detras_de_positivas():
    assert sort_like_clingo(["-a", "b", "-f(1)", "g(2)"]) == ["b", "-a", "g(2)", "-f(1)"]


@pytest.mark.task(taskno=3)
def test_funciones_primero_por_aridad():
    assert sort_like_clingo(["a(1,1)", "z(1)", "(1,2)", "(5,)"]) == ["(5,)", "z(1)", "(1,2)", "a(1,1)"]


@pytest.mark.task(taskno=3)
def test_normaliza_la_forma_escrita():
    assert sort_like_clingo(["f(2-1)", "(3)"]) == ["3", "f(1)"]


@pytest.mark.task(taskno=3)
def test_lista_vacia():
    assert sort_like_clingo([]) == []


@pytest.mark.task(taskno=4)
def test_quita_repetidos_conservando_el_orden():
    assert unique(["b", "a", "b", "c", "a"]) == ["b", "a", "c"]


@pytest.mark.task(taskno=4)
def test_escrituras_distintas_del_mismo_simbolo():
    assert unique(["f(2)", "f(1+1)", "f(4/2)", "(2)", "2"]) == ["f(2)", "2"]


@pytest.mark.task(taskno=4)
def test_distingue_lo_que_parece_igual():
    assert unique(["a", '"a"', "-a", "a()", "(a,)"]) == ["a", '"a"', "-a", "(a,)"]


@pytest.mark.task(taskno=4)
def test_coma_final_en_tupla():
    assert unique(["(1,2)", "(1,2,)"]) == ["(1,2)"]
