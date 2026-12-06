from itertools import combinations

import clingo
import pytest

from assumptions_cores import answer_queries, check_with, explain, minimal_explanation, models_under

PROGRAM = "{a; b; c; d}. :- a, b. :- c, not d."

# Configurador de un portátil: algunas opciones son incompatibles.
LAPTOP = """
option(gpu; slim; big_battery; touch; cheap; oled).
{ pick(O) : option(O) }.
:- pick(gpu), pick(slim).
:- pick(big_battery), pick(slim).
:- pick(oled), pick(cheap).
:- pick(touch), pick(cheap), not pick(slim).
#show pick/1.
"""


def _sat(program, literals):
    """Comprobación independiente de satisfacibilidad, para validar minimalidad."""
    ctl = clingo.Control()
    ctl.add(program)
    ctl.ground()
    assumptions = []
    for text in literals:
        positive = not text.startswith("not ")
        symbol = clingo.parse_term(text if positive else text[4:])
        assumptions.append((symbol, positive))
    return ctl.solve(assumptions=assumptions).satisfiable


@pytest.mark.task(taskno=1)
def test_compatibles():
    assert check_with(PROGRAM, ["a", "c", "d"], ["b"]) is True


@pytest.mark.task(taskno=1)
def test_incompatibles():
    assert check_with(PROGRAM, ["a", "b"], []) is False
    assert check_with(PROGRAM, ["c"], ["d"]) is False


@pytest.mark.task(taskno=1)
def test_sin_suposiciones():
    assert check_with(PROGRAM, [], []) is True


@pytest.mark.task(taskno=1)
def test_atomo_inexistente_verdadero_es_imposible():
    assert check_with(PROGRAM, ["fantasma"], []) is False


@pytest.mark.task(taskno=1)
def test_atomo_inexistente_falso_no_molesta():
    assert check_with(PROGRAM, ["a"], ["fantasma"]) is True
    # Si pasas ("fantasma", False) tal cual, clingo lo convierte en el
    # literal 1, que aquí es el de `a`, y `a` choca con `b`.
    assert check_with(PROGRAM, ["b"], ["fantasma"]) is True
    assert check_with(PROGRAM, ["b"], ["a", "fantasma"]) is True


@pytest.mark.task(taskno=1)
def test_contradiccion_directa():
    assert check_with(PROGRAM, ["a"], ["a"]) is False


@pytest.mark.task(taskno=2)
def test_modelos_bajo_literales():
    assert models_under("{a; b}. c :- a, b.", ["a"]) == [["a"], ["a", "b", "c"]]


@pytest.mark.task(taskno=2)
def test_literales_negativos():
    assert models_under("{a; b}. c :- a, b.", ["not a", "b"]) == [["b"]]


@pytest.mark.task(taskno=2)
def test_inexistentes():
    assert models_under("{a}.", ["zz"]) == []
    assert models_under("{a}.", ["not zz"]) == [[], ["a"]]
    assert models_under("{a; b}. :- a, b.", ["b", "not zz"]) == [["b"]]


@pytest.mark.task(taskno=2)
def test_las_suposiciones_no_persisten():
    # Cada llamada crea su propio Control, pero comprobamos también que
    # los resultados no dependen de llamadas anteriores.
    assert models_under("{a}.", ["a"]) == [["a"]]
    assert models_under("{a}.", []) == [[], ["a"]]


@pytest.mark.task(taskno=3)
def test_explica_conflicto_simple():
    assert explain(PROGRAM, ["a", "b"]) == ["a", "b"]


@pytest.mark.task(taskno=3)
def test_explica_con_negacion():
    assert explain(PROGRAM, ["c", "not d"]) == ["c", "not d"]


@pytest.mark.task(taskno=3)
def test_explicacion_es_subconjunto_insatisfacible():
    assumptions = ["a", "c", "not d", "b"]
    core = explain(PROGRAM, assumptions)
    assert set(core) <= set(assumptions)
    assert not _sat(PROGRAM, core)


@pytest.mark.task(taskno=3)
def test_satisfacible_no_tiene_explicacion():
    assert explain(PROGRAM, ["a", "c", "d"]) is None


@pytest.mark.task(taskno=3)
def test_programa_insatisfacible_por_si_solo():
    assert explain("{x}. y. :- y.", ["x"]) == []


@pytest.mark.task(taskno=4)
def test_minima_entre_dos_conflictos():
    core = minimal_explanation(PROGRAM, ["a", "c", "not d", "b"])
    assert core in (["a", "b"], ["c", "not d"])


@pytest.mark.task(taskno=4)
def test_minima_en_configurador():
    picks = ["pick(gpu)", "pick(touch)", "pick(oled)", "pick(slim)", "pick(cheap)", "pick(big_battery)"]
    core = minimal_explanation(LAPTOP, picks)
    assert core is not None and set(core) <= set(picks)
    assert not _sat(LAPTOP, core)
    for smaller in combinations(core, len(core) - 1):
        assert _sat(LAPTOP, list(smaller)), f"{core} no es mínimo: sobra algo"


@pytest.mark.task(taskno=4)
def test_minima_con_cadena_de_tres():
    program = "{a; b; c; d; e}. :- a, b, c."
    core = minimal_explanation(program, ["d", "a", "e", "b", "c"])
    assert core == ["a", "b", "c"]


@pytest.mark.task(taskno=4)
def test_minima_satisfacible():
    assert minimal_explanation(PROGRAM, ["a"]) is None


@pytest.mark.task(taskno=5)
def test_consultas_en_serie():
    queries = [["pick(gpu)", "pick(slim)"], ["pick(gpu)"], ["pick(slim)"], ["pick(oled)", "not pick(cheap)"], ["pick(oled)", "pick(cheap)"], []]
    assert answer_queries(LAPTOP, queries) == [False, True, True, True, False, True]


@pytest.mark.task(taskno=5)
def test_consultas_con_inexistentes():
    assert answer_queries(LAPTOP, [["pick(teclado)"], ["not pick(teclado)"]]) == [False, True]


@pytest.mark.task(taskno=5)
def test_un_solo_grounding(monkeypatch):
    calls = []
    original = clingo.Control.ground

    def spy(self, *args, **kwargs):
        calls.append(1)
        return original(self, *args, **kwargs)

    monkeypatch.setattr(clingo.Control, "ground", spy)
    answer_queries(LAPTOP, [["pick(gpu)"]] * 25)
    assert len(calls) == 1
