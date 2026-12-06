import clingo
import pytest
from clingo import Function, Number, String, Tuple_

from grounding_context import (
    MathContext,
    PyContext,
    ground_with_script,
    to_symbol,
    undefined_functions,
)


def models(program, context=None):
    ctl = clingo.Control(["0"])
    ctl.add(program)
    ctl.ground(context=context)
    found = []
    ctl.solve(on_model=lambda m: found.append(sorted(str(s) for s in m.symbols(shown=True))))
    return sorted(found)


@pytest.mark.task(taskno=1)
def test_gcd_directo():
    assert MathContext().gcd(Number(12), Number(18)) == Number(6)


@pytest.mark.task(taskno=1)
def test_gcd_en_un_programa():
    program = "pair(12,18). pair(7,5). g(A,B,@gcd(A,B)) :- pair(A,B)."
    assert models(program, MathContext()) == [["g(12,18,6)", "g(7,5,1)", "pair(12,18)", "pair(7,5)"]]


@pytest.mark.task(taskno=1)
def test_divisors_devuelve_varios_simbolos():
    assert models("d(@divisors(12)).", MathContext()) == [["d(1)", "d(12)", "d(2)", "d(3)", "d(4)", "d(6)"]]


@pytest.mark.task(taskno=1)
def test_divisors_como_generador_en_el_cuerpo():
    program = "perfect(N) :- N = 2..30, N = #sum { D : D = @divisors(N), D < N }."
    assert models(program, MathContext()) == [["perfect(28)", "perfect(6)"]]


@pytest.mark.task(taskno=1)
def test_words_parte_una_cadena():
    assert models('w(@words("hola  mundo cruel")).', MathContext()) == [['w("cruel")', 'w("hola")', 'w("mundo")']]


@pytest.mark.task(taskno=1)
def test_words_de_cadena_vacia_no_produce_nada():
    assert models('w(@words("")). ok.', MathContext()) == [["ok"]]


@pytest.mark.task(taskno=1)
def test_excepcion_se_propaga_tal_cual():
    with pytest.raises(ValueError):
        models("d(@divisors(0)).", MathContext())


@pytest.mark.task(taskno=2)
def test_to_symbol_basicos():
    assert to_symbol(3) == Number(3)
    assert to_symbol("hola") == String("hola")
    assert to_symbol((1, "a")) == Tuple_([Number(1), String("a")])
    assert to_symbol(Function("k")) == Function("k")


@pytest.mark.task(taskno=2)
def test_to_symbol_rechaza_lo_demas():
    for bad in (True, 2.5, None, [1]):
        with pytest.raises(TypeError):
            to_symbol(bad)


@pytest.mark.task(taskno=2)
def test_pycontext_con_funciones_normales():
    ctx = PyContext(double=lambda x: 2 * x, shout=lambda s: s.upper() + "!")
    assert models('a(@double(21)). b(@shout("hola")).', ctx) == [['a(42)', 'b("HOLA!")']]


@pytest.mark.task(taskno=2)
def test_pycontext_lista_y_tuplas():
    ctx = PyContext(pairs=lambda n: [(i, i * i) for i in range(1, n + 1)])
    assert models("sq(@pairs(3)).", ctx) == [["sq((1,1))", "sq((2,4))", "sq((3,9))"]]


@pytest.mark.task(taskno=2)
def test_pycontext_deja_pasar_constantes_como_symbol():
    ctx = PyContext(name=lambda s: s.name)
    assert models("n(@name(lunes)).", ctx) == [['n("lunes")']]


@pytest.mark.task(taskno=2)
def test_pycontext_funcion_desconocida():
    ctx = PyContext(double=lambda x: 2 * x)
    with pytest.raises(AttributeError):
        models("a(@triple(1)).", ctx)


@pytest.mark.task(taskno=3)
def test_sin_funciones():
    assert undefined_functions("a. b :- a.") == []


@pytest.mark.task(taskno=3)
def test_funciones_no_definidas():
    program = "p(@foo(1)). q(@bar). r(@foo(2)). s(X) :- X = @baz(1, 2)."
    assert undefined_functions(program) == ["bar", "baz", "foo"]


@pytest.mark.task(taskno=3)
def test_otras_operaciones_indefinidas_no_cuentan():
    assert undefined_functions("s(a+1). p(@f(1)).") == ["f"]


@pytest.mark.task(taskno=4)
def test_script_define_una_funcion():
    program = """
#script (python)
from clingo import Number
def gc_tri(n):
    return Number(n.number * (n.number + 1) // 2)
#end.
t(@gc_tri(4)).
"""
    assert ground_with_script(program) == [["t(10)"]]


@pytest.mark.task(taskno=4)
def test_el_contexto_gana_al_script():
    program = """
#script (python)
from clingo import Number
def gc_who(x):
    return Number(100)
#end.
w(@gc_who(1)).
"""

    class Ctx:
        def gc_who(self, x):
            return Number(1)

    assert ground_with_script(program, Ctx()) == [["w(1)"]]


@pytest.mark.task(taskno=4)
def test_las_funciones_del_script_son_globales():
    ground_with_script("""
#script (python)
from clingo import String
def gc_leak():
    return String("sigo aqui")
#end.
""")
    # Un Control nuevo, sin #script y sin contexto, sigue viendo gc_leak.
    assert models("l(@gc_leak).") == [['l("sigo aqui")']]
