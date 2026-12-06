import clingo
import pytest
from clingo import parse_term

from graph_coloring_io import chromatic_number, colorings, extend_coloring, graph_facts

TRIANGLE = {"a": ["b", "c"], "b": ["c"]}
SQUARE = {1: [2], 2: [3], 3: [4], 4: [1]}


def atoms_of(program: str) -> set:
    ctl = clingo.Control()
    ctl.add(program)
    ctl.ground()
    found = set()
    ctl.solve(on_model=lambda m: found.update(m.symbols(atoms=True)))
    return found


def valid(graph, coloring, colors):
    nodes = set(graph) | {v for vs in graph.values() for v in vs}
    if set(coloring) != nodes:
        return False
    if any(c not in colors for c in coloring.values()):
        return False
    return all(coloring[u] != coloring[v] for u, vs in graph.items() for v in vs)


def as_set(dicts):
    return {frozenset(d.items()) for d in dicts}


# --- Tarea 1 -----------------------------------------------------------------

@pytest.mark.task(taskno=1)
def test_hechos_de_un_triangulo():
    atoms = atoms_of(graph_facts(TRIANGLE, ["red", "green"]))
    expected = {
        parse_term(t)
        for t in [
            'node("a")', 'node("b")', 'node("c")',
            'edge("a","b")', 'edge("a","c")', 'edge("b","c")',
            'color("red")', 'color("green")',
        ]
    }
    assert atoms == expected


@pytest.mark.task(taskno=1)
def test_los_vecinos_tambien_son_nodos():
    atoms = atoms_of(graph_facts({"x": ["y"]}, []))
    assert parse_term('node("y")') in atoms


@pytest.mark.task(taskno=1)
def test_nodos_aislados():
    atoms = atoms_of(graph_facts({"solo": []}, [1]))
    assert atoms == {parse_term('node("solo")'), parse_term("color(1)")}


@pytest.mark.task(taskno=1)
def test_enteros_y_cadenas_no_se_mezclan():
    atoms = atoms_of(graph_facts({1: ["1"]}, []))
    assert {parse_term("node(1)"), parse_term('node("1")'), parse_term('edge(1,"1")')} <= atoms


@pytest.mark.task(taskno=1)
def test_tuplas_como_nodos():
    atoms = atoms_of(graph_facts({(0, 0): [(0, 1)]}, []))
    assert parse_term("edge((0,0),(0,1))") in atoms


@pytest.mark.task(taskno=1)
def test_nombres_hostiles():
    evil = 'x"). color(9). node("y'
    atoms = atoms_of(graph_facts({evil: []}, ["red"]))
    assert len(atoms) == 2
    assert parse_term("color(9)") not in atoms


@pytest.mark.task(taskno=1)
def test_grafo_vacio():
    assert atoms_of(graph_facts({}, [])) == set()


# --- Tarea 2 -----------------------------------------------------------------

@pytest.mark.task(taskno=2)
def test_triangulo_con_tres_colores_tiene_seis_coloreados():
    result = colorings(TRIANGLE, ["r", "g", "b"])
    assert len(result) == 6
    assert len(as_set(result)) == 6
    assert all(valid(TRIANGLE, c, ["r", "g", "b"]) for c in result)


@pytest.mark.task(taskno=2)
def test_triangulo_con_dos_colores_no_tiene_ninguno():
    assert colorings(TRIANGLE, ["r", "g"]) == []


@pytest.mark.task(taskno=2)
def test_cuadrado_con_dos_colores():
    assert as_set(colorings(SQUARE, [0, 1])) == as_set(
        [{1: 0, 2: 1, 3: 0, 4: 1}, {1: 1, 2: 0, 3: 1, 4: 0}]
    )


@pytest.mark.task(taskno=2)
def test_respeta_el_limite():
    assert len(colorings(SQUARE, ["r", "g", "b"], limit=4)) == 4


@pytest.mark.task(taskno=2)
def test_los_tipos_vuelven_intactos():
    result = colorings({1: ["1"]}, [(255, 0, 0), (0, 0, 255)])
    assert len(result) == 2
    for coloring in result:
        assert set(coloring) == {1, "1"}
        assert all(isinstance(c, tuple) for c in coloring.values())


@pytest.mark.task(taskno=2)
def test_nombres_con_comillas_y_barras():
    weird = 'nodo "raro" \\ 1'
    result = colorings({weird: ["otro"]}, ["c1", "c2"])
    assert len(result) == 2
    assert all(weird in c for c in result)


@pytest.mark.task(taskno=2)
def test_bucle_es_incoloreable():
    assert colorings({"a": ["a"]}, ["r", "g", "b"]) == []


@pytest.mark.task(taskno=2)
def test_grafo_vacio_tiene_un_coloreado_vacio():
    assert colorings({}, ["r"]) == [{}]


@pytest.mark.task(taskno=2)
def test_sin_colores_no_hay_coloreado():
    assert colorings({"a": []}, []) == []


# --- Tarea 3 -----------------------------------------------------------------

@pytest.mark.task(taskno=3)
def test_completa_un_coloreado_parcial():
    result = extend_coloring(SQUARE, ["r", "g"], {1: "g"})
    assert result == {1: "g", 2: "r", 3: "g", 4: "r"}


@pytest.mark.task(taskno=3)
def test_parcial_imposible():
    assert extend_coloring(SQUARE, ["r", "g"], {1: "g", 2: "g"}) is None


@pytest.mark.task(taskno=3)
def test_parcial_vacio():
    result = extend_coloring(TRIANGLE, ["r", "g", "b"], {})
    assert valid(TRIANGLE, result, ["r", "g", "b"])


@pytest.mark.task(taskno=3)
def test_parcial_con_valores_hostiles():
    evil = 'x"). fixed("a","r'
    graph = {evil: ["a"]}
    result = extend_coloring(graph, ["r", "g"], {evil: "g"})
    assert result == {evil: "g", "a": "r"}


@pytest.mark.task(taskno=3)
def test_nodo_desconocido():
    with pytest.raises(ValueError):
        extend_coloring(TRIANGLE, ["r", "g", "b"], {"z": "r"})


@pytest.mark.task(taskno=3)
def test_color_desconocido():
    with pytest.raises(ValueError):
        extend_coloring(TRIANGLE, ["r", "g", "b"], {"a": "violeta"})


# --- Tarea 4 -----------------------------------------------------------------

@pytest.mark.task(taskno=4)
@pytest.mark.parametrize(
    "graph, expected",
    [
        ({}, 0),
        ({"a": []}, 1),
        ({"a": ["b"]}, 2),
        (TRIANGLE, 3),
        (SQUARE, 2),
        ({1: [2, 3, 4], 2: [3, 4], 3: [4]}, 4),
        ({i: [(i % 5) + 1] for i in range(1, 6)}, 3),
    ],
)
def test_numero_cromatico(graph, expected):
    assert chromatic_number(graph) == expected


@pytest.mark.task(taskno=4)
def test_grafo_con_bucle():
    assert chromatic_number({"a": ["b"], "b": ["b"]}) is None
