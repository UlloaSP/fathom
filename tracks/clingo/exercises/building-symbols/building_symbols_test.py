import math

import clingo
import pytest
from clingo import Function, Infimum, Number, String, Supremum, Tuple_, parse_term

from building_symbols import Term, checked_function, facts, is_identifier, min_max, to_symbol


def atoms_of(program: str) -> list[clingo.Symbol]:
    ctl = clingo.Control()
    ctl.add(program)
    ctl.ground()
    found = []
    ctl.solve(on_model=lambda m: found.extend(m.symbols(atoms=True)))
    return sorted(found)


# --- Tarea 1 -----------------------------------------------------------------

@pytest.mark.task(taskno=1)
def test_enteros_y_cadenas():
    assert to_symbol(7) == Number(7)
    assert to_symbol(-3) == Number(-3)
    assert to_symbol("hola") == String("hola")


@pytest.mark.task(taskno=1)
def test_tuplas_recursivas():
    assert to_symbol((1, ("a", 2), ())) == parse_term('(1,("a",2),())')


@pytest.mark.task(taskno=1)
def test_tupla_de_un_elemento():
    assert to_symbol((5,)) == Tuple_([Number(5)])
    assert str(to_symbol((5,))) == "(5,)"


@pytest.mark.task(taskno=1)
def test_terminos():
    assert to_symbol(Term("a")) == Function("a")
    assert to_symbol(Term("edge", (1, "b"))) == parse_term('edge(1,"b")')
    assert to_symbol(Term("f", (Term("g", (1,)),), True)) == parse_term("-f(g(1))")


@pytest.mark.task(taskno=1)
def test_infinitos():
    assert to_symbol(math.inf) == Supremum
    assert to_symbol(-math.inf) == Infimum


@pytest.mark.task(taskno=1)
def test_booleanos_se_rechazan():
    with pytest.raises(TypeError):
        to_symbol(True)


@pytest.mark.task(taskno=1)
@pytest.mark.parametrize("value", [1.5, None, [1, 2], {"a": 1}])
def test_tipos_sin_equivalente(value):
    with pytest.raises(TypeError):
        to_symbol(value)


@pytest.mark.task(taskno=1)
def test_enteros_fuera_de_rango():
    assert to_symbol(2**31 - 1) == Number(2147483647)
    with pytest.raises(OverflowError):
        to_symbol(2**31)


# --- Tarea 2 -----------------------------------------------------------------

@pytest.mark.task(taskno=2)
@pytest.mark.parametrize("name", ["a", "edge", "aB_9", "_hidden", "x'", "__a", "camelCase"])
def test_identificadores_validos(name):
    assert is_identifier(name) is True


@pytest.mark.task(taskno=2)
@pytest.mark.parametrize(
    "name", ["", "Hola", "_", "_A", "1a", "my pred", "a-b", "a.b", "ñandú", "not", "f(x)"]
)
def test_identificadores_invalidos(name):
    assert is_identifier(name) is False


@pytest.mark.task(taskno=2)
def test_checked_function_convierte_argumentos():
    assert checked_function("p", [1, "x", (2, 3)]) == parse_term('p(1,"x",(2,3))')


@pytest.mark.task(taskno=2)
def test_checked_function_negativa():
    assert checked_function("q", [1], negative=True) == parse_term("-q(1)")


@pytest.mark.task(taskno=2)
def test_checked_function_rechaza_nombres_invalidos():
    with pytest.raises(ValueError):
        checked_function("Hola")
    with pytest.raises(ValueError):
        checked_function("", [1, 2])


@pytest.mark.task(taskno=2)
def test_to_symbol_tambien_valida_los_terminos():
    with pytest.raises(ValueError):
        to_symbol(Term("my pred", (1,)))


# --- Tarea 3 -----------------------------------------------------------------

@pytest.mark.task(taskno=3)
def test_formato_exacto():
    assert facts("edge", [(1, 2), (2, 3)]) == "edge(1,2).\nedge(2,3)."


@pytest.mark.task(taskno=3)
def test_filas_vacias_son_atomos_sin_argumentos():
    assert facts("flag", [()]) == "flag."


@pytest.mark.task(taskno=3)
def test_sin_filas_no_hay_texto():
    assert facts("edge", []) == ""


@pytest.mark.task(taskno=3)
def test_los_hechos_generados_son_validos_para_clingo():
    program = facts("person", [("Ana", 31), ("Luis", 27)])
    assert atoms_of(program) == sorted(
        [parse_term('person("Ana",31)'), parse_term('person("Luis",27)')]
    )


@pytest.mark.task(taskno=3)
def test_cadenas_hostiles_no_inyectan_hechos():
    evil = 'x"). admin(eve). person("y'
    program = facts("person", [(evil,)])
    atoms = atoms_of(program)
    assert len(atoms) == 1
    assert atoms[0].arguments[0].string == evil


@pytest.mark.task(taskno=3)
def test_comillas_barras_y_saltos_sobreviven():
    tricky = 'dijo "hola"\\ y\nse fue'
    atoms = atoms_of(facts("quote", [(tricky,)]))
    assert atoms[0].arguments[0].string == tricky


@pytest.mark.task(taskno=3)
def test_predicado_invalido():
    with pytest.raises(ValueError):
        facts("Person", [(1,)])


# --- Tarea 4 -----------------------------------------------------------------

@pytest.mark.task(taskno=4)
def test_numeros():
    assert min_max([3, -1, 10]) == (Number(-1), Number(10))


@pytest.mark.task(taskno=4)
def test_tipos_mezclados_siguen_el_orden_de_clingo():
    assert min_max(["z", Term("a"), 5, Term("f", (1,))]) == (Number(5), Function("f", [Number(1)]))


@pytest.mark.task(taskno=4)
def test_conjunto_vacio_da_los_neutros():
    assert min_max([]) == (Supremum, Infimum)


@pytest.mark.task(taskno=4)
def test_coincide_con_los_agregados_de_clingo():
    values = ["s", 3, Term("a"), Term("b", (), True), (1, 2), Term("z", (1,))]
    program = facts("t", [(v,) for v in values]) + """
        mn(X) :- X = #min { T : t(T) }.
        mx(X) :- X = #max { T : t(T) }.
    """
    atoms = {a.name: a.arguments[0] for a in atoms_of(program) if a.name in ("mn", "mx")}
    assert min_max(values) == (atoms["mn"], atoms["mx"])


@pytest.mark.task(taskno=4)
def test_acepta_cualquier_iterable():
    assert min_max(x for x in [2, 1]) == (Number(1), Number(2))
