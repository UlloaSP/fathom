import itertools

import clingo
import pytest

from propagator_propagate import AllDifferent, conflicts, solve_all_different


def assignment_program(items, values, extra=""):
    return (f"item(1..{items}). value(1..{values}).\n"
            "1 { assign(I,V) : value(V) } 1 :- item(I).\n"
            "#show assign/2.\n" + extra)


def models_with(propagator, program, threads=1):
    args = ["0"] + ([f"--parallel-mode={threads}"] if threads > 1 else [])
    ctl = clingo.Control(args)
    ctl.register_propagator(propagator)
    ctl.add(program)
    ctl.ground()
    found = []
    ctl.solve(on_model=lambda m: found.append(sorted(str(s) for s in m.symbols(shown=True))))
    return sorted(found)


def expected_permutations(n):
    return sorted(sorted(f"assign({i},{v})" for i, v in zip(range(1, n + 1), perm))
                  for perm in itertools.permutations(range(1, n + 1)))


class StateProbe:
    """Mezcla que comprueba, tras cada propagate, que el estado del hilo es coherente."""

    def init(self, init):
        super().init(init)
        self.probe_by_value = {}
        for atom in init.symbolic_atoms.by_signature(self.name, 2):
            lit = init.solver_literal(atom.literal)
            self.probe_by_value.setdefault(atom.symbol.arguments[1], set()).add(lit)
        self.propagate_calls = 0
        self.undo_calls = 0

    def propagate(self, control, changes):
        self.propagate_calls += 1
        super().propagate(control, changes)
        assignment = control.assignment
        if assignment.has_conflict:
            return
        for value, lit in self.state[control.thread_id].items():
            assert assignment.is_true(lit), f"estado obsoleto: {value} sigue ocupado por un literal que ya no es verdadero"
            assert lit in self.probe_by_value[value]

    def undo(self, thread_id, assignment, changes):
        self.undo_calls += 1
        super().undo(thread_id, assignment, changes)


def probed(cls_kwargs):
    class Probed(StateProbe, AllDifferent):
        pass
    return Probed(**cls_kwargs)


# --- Tarea 1 ---------------------------------------------------------------

@pytest.mark.task(taskno=1)
def test_solo_conflictos_da_permutaciones():
    prop = AllDifferent("assign", propagate_values=False)
    assert models_with(prop, assignment_program(3, 3)) == expected_permutations(3)


@pytest.mark.task(taskno=1)
def test_mas_items_que_valores_es_insatisfacible():
    assert models_with(AllDifferent("assign", propagate_values=False), assignment_program(4, 3)) == []


@pytest.mark.task(taskno=1)
def test_estado_coherente_y_undo_llamado():
    prop = probed({"name": "assign", "propagate_values": False})
    found = models_with(prop, assignment_program(4, 4))
    assert found == expected_permutations(4)
    assert prop.propagate_calls > 0
    assert prop.undo_calls > 0


@pytest.mark.task(taskno=1)
@pytest.mark.parametrize("threads", [2, 4])
def test_estado_por_hilo(threads):
    prop = probed({"name": "assign", "propagate_values": False})
    assert models_with(prop, assignment_program(4, 4), threads) == expected_permutations(4)


@pytest.mark.task(taskno=1)
def test_hechos_en_el_mismo_valor():
    program = assignment_program(3, 3, "assign(1,1). assign(2,1).")
    assert models_with(AllDifferent("assign", propagate_values=False), program) == []


@pytest.mark.task(taskno=1)
def test_hecho_que_fija_un_valor():
    program = assignment_program(3, 3, "assign(1,2).")
    found = models_with(AllDifferent("assign", propagate_values=False), program)
    assert found == [m for m in expected_permutations(3) if "assign(1,2)" in m]


# --- Tarea 2 ---------------------------------------------------------------

class PropagationProbe(StateProbe):
    """Comprueba que, tras propagate, ningún otro ítem puede tomar un valor recién ocupado."""

    def propagate(self, control, changes):
        super().propagate(control, changes)
        assignment = control.assignment
        if assignment.has_conflict or not control.propagate():
            return
        for lit in changes:
            if not assignment.is_true(lit):
                continue
            for value, lits in self.probe_by_value.items():
                if lit in lits:
                    for other in lits - {lit}:
                        assert assignment.is_false(other), f"{value} ocupado pero otro literal sigue libre"


@pytest.mark.task(taskno=2)
def test_propagacion_falsea_el_resto_del_valor():
    class Probed(PropagationProbe, AllDifferent):
        pass
    prop = Probed("assign", propagate_values=True)
    assert models_with(prop, assignment_program(4, 4)) == expected_permutations(4)


@pytest.mark.task(taskno=2)
def test_propagacion_con_mas_valores_que_items():
    class Probed(PropagationProbe, AllDifferent):
        pass
    found = models_with(Probed("assign"), assignment_program(2, 3))
    assert len(found) == 6


@pytest.mark.task(taskno=2)
@pytest.mark.parametrize("threads", [2, 4])
def test_propagacion_en_paralelo(threads):
    class Probed(PropagationProbe, AllDifferent):
        pass
    assert models_with(Probed("assign"), assignment_program(4, 4), threads) == expected_permutations(4)


# --- Tarea 3 ---------------------------------------------------------------

@pytest.mark.task(taskno=3)
def test_solve_all_different_basico():
    assert solve_all_different(assignment_program(3, 3), "assign") == expected_permutations(3)


@pytest.mark.task(taskno=3)
def test_solve_all_different_otro_nombre_y_show():
    program = ("1 { color(N,C) : c(C) } 1 :- n(N). n(a;b). c(red;green).\n"
               "#show color/2.")
    assert solve_all_different(program, "color") == [
        ["color(a,green)", "color(b,red)"],
        ["color(a,red)", "color(b,green)"],
    ]


@pytest.mark.task(taskno=3)
@pytest.mark.parametrize("threads", [1, 2, 4])
def test_solve_all_different_hilos(threads):
    assert solve_all_different(assignment_program(5, 5), "assign", threads) == expected_permutations(5)


# --- Tarea 4 ---------------------------------------------------------------

class CheckOnly:
    """Versión de referencia que solo comprueba asignaciones totales."""

    def init(self, init):
        self.by_value = {}
        for atom in init.symbolic_atoms.by_signature("assign", 2):
            self.by_value.setdefault(atom.symbol.arguments[1], []).append(init.solver_literal(atom.literal))

    def check(self, control):
        a = control.assignment
        for lits in self.by_value.values():
            true = [l for l in lits if a.is_true(l)]
            if len(true) > 1:
                control.add_clause([-true[0], -true[1]])
                return


@pytest.mark.task(taskno=4)
def test_conflicts_devuelve_un_entero_no_negativo():
    n = conflicts(assignment_program(3, 3), AllDifferent("assign"))
    assert isinstance(n, int) and n >= 0


@pytest.mark.task(taskno=4)
def test_propagar_ahorra_conflictos_frente_a_check():
    program = assignment_program(5, 5)
    with_propagation = conflicts(program, AllDifferent("assign", propagate_values=True))
    check_only = conflicts(program, CheckOnly())
    assert with_propagation * 3 < check_only
