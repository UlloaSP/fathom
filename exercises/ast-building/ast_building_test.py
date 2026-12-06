import clingo
import pytest
from clingo import ast
from clingo.ast import ASTType

from ast_building import choice, literal, relocate, rule, solve_statements, term


def _locations(node):
    found = []
    if "location" in node.keys():
        found.append(node.location)
    for key in node.child_keys:
        child = getattr(node, key)
        if child is None:
            continue
        for item in ([child] if isinstance(child, ast.AST) else child):
            found.extend(_locations(item))
    return found


@pytest.mark.task(taskno=1)
def test_numeros():
    t = term(42)
    assert t.ast_type == ASTType.SymbolicTerm and str(t) == "42"
    assert str(term(-7)) == "-7"


@pytest.mark.task(taskno=1)
def test_variables():
    assert term("X").ast_type == ASTType.Variable
    assert str(term("Count")) == "Count"
    assert term("_Tmp").ast_type == ASTType.Variable


@pytest.mark.task(taskno=1)
def test_constantes_y_simbolos():
    t = term("red")
    assert t.ast_type == ASTType.SymbolicTerm and t.symbol == clingo.Function("red")
    assert str(term(clingo.Function("f", [clingo.Number(1)]))) == "f(1)"


@pytest.mark.task(taskno=1)
def test_las_cadenas_se_escapan():
    assert str(term(clingo.String('di "hola"'))) == '"di \\"hola\\""'


@pytest.mark.task(taskno=1)
def test_booleanos_y_otros_tipos_no_son_terminos():
    with pytest.raises(TypeError):
        term(True)
    with pytest.raises(TypeError):
        term(1.5)
    with pytest.raises(TypeError):
        term("")


@pytest.mark.task(taskno=2)
def test_literales():
    assert str(literal("edge", [1, "X"])) == "edge(1,X)"
    assert str(literal("done")) == "done"
    assert str(literal("q", ["X"], "not")) == "not q(X)"
    assert str(literal("q", [], "not not")) == "not not q"


@pytest.mark.task(taskno=2)
def test_signo_desconocido():
    with pytest.raises(ValueError):
        literal("q", [], "nope")


@pytest.mark.task(taskno=2)
def test_reglas_y_hechos():
    assert str(rule(literal("a"))) == "a."
    path = rule(literal("path", ["X", "Y"]), [literal("edge", ["X", "Y"])])
    assert str(path) == "path(X,Y) :- edge(X,Y)."


@pytest.mark.task(taskno=2)
def test_restriccion():
    c = rule(None, [literal("p", ["X"]), literal("q", ["X"], "not")])
    assert str(c) == "#false :- p(X); not q(X)."


@pytest.mark.task(taskno=2)
def test_equivale_a_parsear_el_texto():
    stms = []
    ast.parse_string("path(X,Z) :- path(X,Y); edge(Y,Z).", stms.append)
    built = rule(literal("path", ["X", "Z"]), [literal("path", ["X", "Y"]), literal("edge", ["Y", "Z"])])
    assert built == stms[1]


@pytest.mark.task(taskno=3)
def test_eleccion_con_cotas():
    assert str(choice("pick", ["a", "b", "c"], 1, 2)) == "1 <= { pick(a); pick(b); pick(c) } <= 2."


@pytest.mark.task(taskno=3)
def test_eleccion_sin_cotas_y_con_cuerpo():
    assert str(choice("x", [1, 2])) == "{ x(1); x(2) }."
    assert str(choice("x", [1], upper=0, body=[literal("off")])) == "{ x(1) } <= 0 :- off."
    assert str(choice("x", [1], lower=1)) == "1 <= { x(1) }."


@pytest.mark.task(taskno=3)
def test_eleccion_resuelve_como_la_textual():
    stms = []
    ast.parse_string("1 { pick(a); pick(b); pick(c) } 2.", stms.append)
    assert solve_statements([choice("pick", ["a", "b", "c"], 1, 2)])[0] == solve_statements(stms)[0]


@pytest.mark.task(taskno=4)
def test_todas_las_ubicaciones_cambian():
    original = rule(literal("p", ["X"]), [literal("q", ["X"]), literal("r", ["X"], "not")])
    moved = relocate(original, "spec.yaml", 12)
    locations = _locations(moved)
    assert len(locations) >= 6
    for loc in locations:
        assert (loc.begin.filename, loc.begin.line, loc.begin.column) == ("spec.yaml", 12, 1)
        assert (loc.end.filename, loc.end.line, loc.end.column) == ("spec.yaml", 12, 1)


@pytest.mark.task(taskno=4)
def test_no_modifica_el_original():
    original = rule(literal("p"), [literal("q")])
    relocate(original, "otro.lp", 3)
    assert {loc.begin.filename for loc in _locations(original)} == {"<generated>"}


@pytest.mark.task(taskno=4)
def test_funciona_con_nodos_parseados():
    stms = []
    ast.parse_string("a :- #count { X : p(X) } > 1.", stms.append)
    moved = relocate(stms[1], "x.lp", 7)
    assert str(moved) == str(stms[1])
    assert {loc.begin.line for loc in _locations(moved)} == {7}


@pytest.mark.task(taskno=5)
def test_resuelve_sentencias_construidas():
    statements = [
        rule(literal("edge", [1, 2])), rule(literal("edge", [2, 3])),
        rule(literal("path", ["X", "Y"]), [literal("edge", ["X", "Y"])]),
        rule(literal("path", ["X", "Z"]), [literal("path", ["X", "Y"]), literal("edge", ["Y", "Z"])]),
    ]
    models, _ = solve_statements(statements)
    assert models == [["edge(1,2)", "edge(2,3)", "path(1,2)", "path(1,3)", "path(2,3)"]]


@pytest.mark.task(taskno=5)
def test_varios_modelos_y_restriccion():
    statements = [choice("pick", ["a", "b"]), rule(None, [literal("pick", ["a"]), literal("pick", ["b"])])]
    models, _ = solve_statements(statements)
    assert models == [[], ["pick(a)"], ["pick(b)"]]


@pytest.mark.task(taskno=5)
def test_error_con_ubicacion_propia():
    unsafe = relocate(rule(literal("p", ["X"])), "spec.yaml", 12)
    models, messages = solve_statements([unsafe])
    assert models is None
    assert any("spec.yaml:12:1" in m and "unsafe" in m for m in messages)


@pytest.mark.task(taskno=5)
def test_los_simbolos_no_se_inyectan():
    # Un nombre de constante raro es UN símbolo, no texto que se vuelva a leer.
    weird = clingo.Function("x). evil(1")
    models, _ = solve_statements([rule(literal("color", [weird]))])
    assert len(models) == 1 and len(models[0]) == 1
