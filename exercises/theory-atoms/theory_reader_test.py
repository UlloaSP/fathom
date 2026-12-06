import clingo
import pytest

from theory_reader import check, evaluate, read_constraints, term_to_python

THEORY = """
#theory lin {
    term     { + : 1, binary, left; - : 1, binary, left; * : 2, binary, left; - : 3, unary };
    constant { - : 0, unary };
    &sum/0 : term, {<=, =, >=, <, >, !=}, constant, any
}.
"""


def _terms(source):
    """Devuelve (ctl, términos). Hay que conservar ctl vivo mientras se usan los términos."""
    ctl = clingo.Control()
    ctl.add(THEORY + source)
    ctl.ground()
    terms = [t for atom in ctl.theory_atoms for el in atom.elements for t in el.terms]
    return ctl, terms


@pytest.mark.task(taskno=1)
def test_numeros_y_simbolos():
    ctl, (n, s, q) = _terms('&sum{ 3; x; "s" } = 0.')
    assert term_to_python(n) == 3
    assert term_to_python(s) == "x"
    assert term_to_python(q) == '"s"'


@pytest.mark.task(taskno=1)
def test_funciones_y_tuplas():
    ctl, (f,) = _terms("&sum{ f(a,2) } = 0.")
    assert term_to_python(f) == ("f", "a", 2)
    ctl, (t,) = _terms("&sum{ (1,b) } = 0.")
    assert term_to_python(t) == (1, "b")


@pytest.mark.task(taskno=1)
def test_listas_y_conjuntos():
    ctl, (lst, st) = _terms("&sum{ [1,a]; {2,b} } = 0.")
    assert term_to_python(lst) == [1, "a"]
    assert term_to_python(st) == frozenset({2, "b"})


@pytest.mark.task(taskno=1)
def test_operadores_son_funciones():
    ctl, (t,) = _terms("&sum{ 2*x(a)+1 } = 0.")
    assert term_to_python(t) == ("+", ("*", 2, ("x", "a")), 1)


@pytest.mark.task(taskno=1)
def test_el_menos_unario_no_se_pliega():
    ctl, (t, u) = _terms("&sum{ -y; -2*3 } = 0.")
    assert term_to_python(t) == ("-", "y")
    assert term_to_python(u) == ("*", ("-", 2), 3)


@pytest.mark.task(taskno=2)
def test_aritmetica_constante():
    ctl, (a, b, c) = _terms("&sum{ 2+3*4; (2+3)*4; -(3*4) } = 0.")
    assert [evaluate(a), evaluate(b), evaluate(c)] == [14, 20, -12]


@pytest.mark.task(taskno=2)
def test_resta_asociativa_por_la_izquierda():
    ctl, (t,) = _terms("&sum{ 10-3-2 } = 0.")
    assert evaluate(t) == 5


@pytest.mark.task(taskno=2)
def test_variables_desde_el_entorno():
    ctl, (t,) = _terms("&sum{ 2*x(a)+1-y } = 0.")
    assert evaluate(t, {"x(a)": 5, "y": 4}) == 7


@pytest.mark.task(taskno=2)
def test_negativos_que_vienen_del_grounding():
    ctl, (t,) = _terms("w(-3). &sum{ W : w(W) } = 0.")
    assert evaluate(t) == -3


@pytest.mark.task(taskno=2)
def test_variable_desconocida():
    ctl, (t,) = _terms("&sum{ z } = 0.")
    with pytest.raises(KeyError):
        evaluate(t, {"x": 1})


KNAPSACK = THEORY + """
item(a,3). item(b,5). item(c,4).
{ take(I) } :- item(I,_).
&sum { W,I : take(I), item(I,W) } <= 8.
&sum { 1,I : take(I), item(I,_) } >= 2 :- take(c).
#show take/1.
"""


@pytest.mark.task(taskno=3)
def test_lee_las_restricciones():
    assert read_constraints(KNAPSACK) == [
        {
            "atom": "&sum{1,a: take(a);1,b: take(b);1,c: take(c)}>=2",
            "elements": [("1,a", ("take(a)",)), ("1,b", ("take(b)",)), ("1,c", ("take(c)",))],
            "op": ">=",
            "bound": 2,
        },
        {
            "atom": "&sum{3,a: take(a);5,b: take(b);4,c: take(c)}<=8",
            "elements": [("3,a", ("take(a)",)), ("4,c", ("take(c)",)), ("5,b", ("take(b)",))],
            "op": "<=",
            "bound": 8,
        },
    ]


@pytest.mark.task(taskno=3)
def test_condiciones_negativas_vacias_y_cotas_negativas():
    program = THEORY + "w(-3). {q}. &sum{ W : w(W); 4 : not q } > -1."
    assert read_constraints(program) == [
        {"atom": "&sum{(-3);4: not q}>(-1)", "elements": [("(-3)", ()), ("4", ("not q",))], "op": ">", "bound": -1},
    ]


@pytest.mark.task(taskno=3)
def test_sin_atomos_de_teoria():
    assert read_constraints(THEORY + "a.") == []


@pytest.mark.task(taskno=4)
def test_mochila():
    assert check(KNAPSACK) == [
        ([], []),
        (["take(a)"], []),
        (["take(a)", "take(b)"], []),
        (["take(a)", "take(b)", "take(c)"], ["&sum{3,a: take(a);5,b: take(b);4,c: take(c)}<=8"]),
        (["take(a)", "take(c)"], []),
        (["take(b)"], []),
        (["take(b)", "take(c)"], ["&sum{3,a: take(a);5,b: take(b);4,c: take(c)}<=8"]),
        (["take(c)"], ["&sum{1,a: take(a);1,b: take(b);1,c: take(c)}>=2"]),
    ]


@pytest.mark.task(taskno=4)
def test_clingo_no_interpreta_la_teoria():
    # Sin propagador, &sum no filtra nada: los 8 modelos existen igualmente.
    assert len(check(KNAPSACK)) == 8


@pytest.mark.task(taskno=4)
def test_operadores_de_comparacion():
    program = THEORY + "{a}. &sum{ 2 : a } != 2. #show a/0."
    assert check(program) == [([], []), (["a"], ["&sum{2: a}!=2"])]


@pytest.mark.task(taskno=4)
def test_condicion_negativa():
    program = THEORY + "{q}. &sum{ 5 : not q } < 3. #show q/0."
    assert check(program) == [([], ["&sum{5: not q}<3"]), (["q"], [])]
