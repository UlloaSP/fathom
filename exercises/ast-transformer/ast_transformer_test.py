import pytest
from clingo import ast
from clingo.ast import ASTType, Transformer

from ast_transformer import add_argument, add_body_literal, answer_sets_after, rename_predicate, relax


@pytest.mark.task(taskno=1)
def test_renombra_cabezas_y_cuerpos():
    assert rename_predicate("p(1). q(X) :- p(X), not p(X+1).", "p", "r") == [
        "#program base.", "r(1).", "q(X) :- r(X); not r((X+1)).",
    ]


@pytest.mark.task(taskno=1)
def test_no_renombra_terminos():
    assert rename_predicate("p(p(1)). f(p).", "p", "r") == ["#program base.", "r(p(1)).", "f(p)."]


@pytest.mark.task(taskno=1)
def test_negacion_clasica_y_pools():
    assert rename_predicate("-p(2). p(3;4).", "p", "r") == ["#program base.", "-r(2).", "r(3;4)."]


@pytest.mark.task(taskno=1)
def test_show_signature_si_show_term_no():
    result = rename_predicate("#show p/1. #show p(X) : p(X).", "p", "r")
    assert result == ["#program base.", "#show r/1.", "#show p(X) : r(X)."]


@pytest.mark.task(taskno=1)
def test_conserva_comentarios_y_externals():
    result = rename_predicate("% nota\n#external p(5).", "p", "r")
    assert result == ["#program base.", "% nota", "#external r(5). [false]"]


@pytest.mark.task(taskno=1)
def test_cualquier_aridad():
    assert rename_predicate("p. p(1). p(1,2).", "p", "z") == ["#program base.", "z.", "z(1).", "z(1,2)."]


@pytest.mark.task(taskno=2)
def test_anade_parametro_de_parte():
    result = add_argument("at(r,1). move(X) :- at(X,1), not at(X,2,3).", "at/2", "t")
    assert result == ["#program base.", "at(r,1,t).", "move(X) :- at(X,1,t); not at(X,2,3)."]


@pytest.mark.task(taskno=2)
def test_anade_variable():
    result = add_argument("at(X,T+1) :- at(X,T), step(T).", "at/2", "S")
    assert result == ["#program base.", "at(X,(T+1),S) :- at(X,T,S); step(T)."]


@pytest.mark.task(taskno=2)
def test_actualiza_show_signature():
    assert add_argument("#show at/2. #show at/1.", "at/2", "0") == [
        "#program base.", "#show at/3.", "#show at/1.",
    ]


@pytest.mark.task(taskno=2)
def test_termino_compuesto_pools_y_negacion():
    assert add_argument("p(1;2). -p(3).", "p/1", "f(0)") == ["#program base.", "p(1,f(0);2,f(0)).", "-p(3,f(0))."]


@pytest.mark.task(taskno=3)
def test_anade_a_todas_las_reglas():
    result = add_body_literal("a. b :- a. :- c. {d}. #show a/0.", "not off")
    assert result == [
        "#program base.", "a :- not off.", "b :- a; not off.", "#false :- c; not off.", "{ d } :- not off.", "#show a/0.",
    ]


@pytest.mark.task(taskno=3)
def test_literal_con_comparacion():
    assert add_body_literal("p(X) :- q(X).", "X > 2") == ["#program base.", "p(X) :- q(X); X > 2."]


@pytest.mark.task(taskno=3)
def test_el_programa_se_puede_apagar():
    program = "\n".join(add_body_literal("a. b :- a.", "not off")) + "\noff."
    assert answer_sets_after(program, lambda s: s) == [["off"]]


@pytest.mark.task(taskno=4)
def test_relajacion():
    result = relax("a :- not b. b :- not a. :- a, b. c :- a, not not d. e. :- not e.")
    assert result == ["#program base.", "a.", "b.", "c :- a.", "e."]


@pytest.mark.task(taskno=4)
def test_relajacion_conserva_otras_sentencias():
    assert relax("#show a/0. {x}. y :- x.") == ["#program base.", "#show a/0.", "{ x }.", "y :- x."]


@pytest.mark.task(taskno=4)
def test_la_relajacion_sobreaproxima():
    program = "n(1..3). in(X) :- n(X), not out(X). out(X) :- n(X), not in(X). :- in(1)."
    relaxed = answer_sets_after("\n".join(relax(program)), lambda s: s)
    assert len(relaxed) == 1
    possible = set(relaxed[0])
    for model in answer_sets_after(program, lambda s: s):
        assert set(model) <= possible


class _Rename(Transformer):
    def visit_SymbolicAtom(self, atom):
        if atom.symbol.ast_type == ASTType.Function and atom.symbol.name == "q":
            return atom.update(symbol=atom.symbol.update(name="z"))
        return atom


def _drop_constraints(stm):
    if stm.ast_type == ASTType.Rule and stm.head.ast_type == ASTType.Literal \
            and stm.head.atom.ast_type == ASTType.BooleanConstant:
        return None
    return stm


@pytest.mark.task(taskno=5)
def test_identidad():
    assert answer_sets_after("p(1..2). {q(X)} :- p(X). :- q(1). #show q/1.", lambda s: s) == [[], ["q(2)"]]


@pytest.mark.task(taskno=5)
def test_descartar_sentencias():
    result = answer_sets_after("{q(1..2)}. :- q(1). #show q/1.", _drop_constraints)
    assert result == [[], ["q(1)"], ["q(1)", "q(2)"], ["q(2)"]]


@pytest.mark.task(taskno=5)
def test_con_transformer():
    result = answer_sets_after("{q(1)}. r :- q(1).", _Rename())
    assert result == [[], ["r", "z(1)"]]


@pytest.mark.task(taskno=5)
def test_respeta_partes_declaradas():
    # La parte step no se instancia: solo se hace grounding de base.
    result = answer_sets_after("a.\n#program step(t).\nb(t).", lambda s: s)
    assert result == [["a"]]
