# Propagar de verdad: propagate y undo

En `propagator-check`, tu propagador esperaba en la puerta: clasp construía un candidato completo y tú lo aceptabas o lo rechazabas. Funciona, pero desperdicia trabajo. Si dos ítems ocupan el mismo valor en la tercera decisión, check no se entera hasta la vigésima, cuando la asignación ya es total, y el solver ha explorado diecisiete decisiones sobre una rama muerta.

Un propagador completo reacciona **en cuanto** cambia algo que le interesa y, además, **deduce**: si el ítem 1 ya ocupa el valor 3, ningún otro ítem puede tomar el 3, y eso se le puede decir al solver de inmediato. A cambio, tienes que llevar estado y deshacerlo con exactitud cada vez que clasp retrocede. Este ejercicio trata de ese contrato.

## Lo que cambia respecto a check

```text
check                                    propagate + undo
─────────────────────────────────────    ──────────────────────────────────────────
te llaman en puntos fijos o al final     te llaman cada vez que cambia un literal
                                         que vigilas
miras toda la asignación                 recibes solo los cambios
no guardas nada                          guardas estado incremental
rechazas candidatos                      rechazas y además deduces
no necesitas deshacer nada               undo deshace tu estado al retroceder
```

## Vigilancias

clasp no te avisa de cualquier cambio: solo de los literales que **vigilas**. Las vigilancias se declaran con `add_watch`:

```python
def init(self, init):
    for atom in init.symbolic_atoms.by_signature("assign", 2):
        lit = init.solver_literal(atom.literal)
        init.add_watch(lit)
```

Tres detalles:

- **Una vigilancia es sobre un literal, no sobre una variable.** `add_watch(5)` te avisa cuando la variable 5 se hace verdadera. Si también quieres saber cuándo se hace falsa, vigila `-5`.
- **`init.add_watch(lit)` vigila en todos los hilos.** Con el segundo argumento, `init.add_watch(lit, thread_id)`, solo en uno. Durante la búsqueda, `control.add_watch`, `control.remove_watch` y `control.has_watch` actúan solo sobre el hilo que llama.
- **Los literales vigilados se congelan solos**, así que el preprocesado no los eliminará.

## `propagate(control, changes)`

```python
def propagate(self, control, changes):
    for lit in changes:
        ...
```

`changes` es la lista de literales vigilados que se han hecho verdaderos desde la última llamada a `propagate` o `undo` en ese hilo. Todos son verdaderos en `control.assignment` cuando te llaman.

Para ver el ritmo real, este propagador vigila `p(i)` y `-p(i)` en el programa `{p(1..3)}. :- p(1), p(2).` y solo imprime lo que recibe:

```text
prop  nivel 2  [-p(1)]
prop  nivel 3  [-p(2)]
prop  nivel 4  [-p(3)]
MODELO []
undo  nivel 4  [-p(3)]
prop  nivel 3  [p(3)]
MODELO [p(3)]
undo  nivel 3  [-p(2), p(3)]
prop  nivel 2  [p(2)]
...
prop  nivel 1  [p(1), -p(2)]
```

Fíjate en tres cosas:

1. Cada decisión de clasp abre un nivel, y el literal decidido llega solo, en una llamada propia.
2. Cuando una decisión implica otros literales vigilados, llegan **juntos**: `[p(1), -p(2)]`. La restricción `:- p(1), p(2).` hizo falso `p(2)` en cuanto `p(1)` fue verdadero.
3. `undo` recibe **todos** los cambios de un nivel, aunque te llegaran en varias llamadas a `propagate`. En `undo nivel 3 [-p(2), p(3)]`, `-p(2)` era la decisión del nivel 3 y `p(3)` llegó después de un retroceso, como consecuencia aprendida en ese mismo nivel.

Los hechos también llegan: si vigilas un literal fijado en el nivel 0, como el literal 1 de los hechos, la primera llamada a `propagate` lo trae. Ese estado no se deshará nunca, porque no se puede retroceder por debajo del nivel 0.

## El trail y los niveles de decisión

La asignación de clasp es una pila: el **trail**. Cada literal asignado se apila en el orden en que se asignó, y la pila está dividida en tramos, uno por nivel de decisión. Retroceder al nivel *n* es cortar la pila al final del tramo *n*.

```text
trail:  [ 1 | 5 | 2  3 | 4 ]
nivel:    0   1    2     3
          ▲        ▲     ▲
          │        │     └─ decisión del nivel 3
          │        └─ decisión del nivel 2 (2) y su consecuencia (3)
          └─ el literal siempre verdadero
```

`Assignment` expone todo esto:

| miembro | qué devuelve |
|---|---|
| `decision_level` | el nivel actual |
| `root_level` | el nivel por debajo del cual no se retrocede |
| `level(lit)` | el nivel en el que se asignó `lit` |
| `decision(n)` | el literal que se decidió en el nivel `n` |
| `trail` | la pila; `trail.begin(n)` y `trail.end(n)` delimitan el tramo del nivel `n` |
| `len(assignment)` | número de variables |

Dos trampas que salen de experimentar con clingo 5.8:

- `level(lit)` de un literal sin asignar no da error: devuelve `4294967295` (el mayor entero sin signo de 32 bits). Comprueba antes con `is_free`.
- `root_level` no es siempre 0 ni constante. Durante la enumeración de modelos, clasp lo sube para fijar lo ya enumerado. No escribas lógica que dependa de su valor.

## `undo(thread_id, assignment, changes)`

Cuando clasp retrocede por encima de niveles en los que te entregó cambios, llama a `undo` con esos literales. Tu trabajo es devolver el estado a como estaba antes de esos cambios.

```python
def undo(self, thread_id, assignment, changes):
    state = self.state[thread_id]
    for lit in changes:
        ...  # olvida lo que propagate registró por `lit`
```

Tres reglas que la documentación deja claras y que conviene tomarse en serio:

- **`undo` no puede modificar el solver.** No hay `control` en su firma por algo: solo actualizas tu estado.
- **Una excepción en `undo` termina el programa.** No se propaga a `solve` como en `check` o `propagate`; el proceso muere. Escribe `undo` lo más simple posible.
- **`undo` recibe todos los cambios que se te entregaron, los procesaras o no.** Si `propagate` salió antes de tiempo por un `add_clause` que devolvió `False`, puede que no registraras parte de `changes`. Tu `undo` tiene que tolerarlo: borra una entrada solo si es la que ese literal creó.

Por defecto, `undo` solo se llama para niveles donde hubo cambios entregados a `propagate`. Con `init.undo_mode = clingo.PropagatorUndoMode.Always` se llama también en niveles donde solo hubo `check`.

## Estado por hilo

Con `--parallel-mode=N`, cada hilo tiene su propia asignación, su propio trail y sus propios retrocesos. Un único diccionario compartido mezclaría la ocupación de un hilo con la de otro, y verías conflictos que no existen o, peor, dejarías pasar modelos inválidos.

La solución estándar es una lista indexada por hilo, dimensionada en `init`:

```python
def init(self, init):
    ...
    self.state = [{} for _ in range(init.number_of_threads)]

def propagate(self, control, changes):
    state = self.state[control.thread_id]

def undo(self, thread_id, assignment, changes):
    state = self.state[thread_id]
```

Los hilos de clasp son hilos nativos. El GIL de Python serializa la ejecución de tus callbacks, pero no su orden: entre dos llamadas de un hilo puede colarse cualquier número de llamadas de otro. Lo único seguro es que cada hilo ve sus propios cambios en orden.

## Deducir: cláusulas como razones

Detectar un conflicto es lo mínimo. Lo potente es **anticiparse**. Cuando `assign(1,3)` se hace verdadero, todos los demás `assign(I,3)` tienen que ser falsos. Para comunicarlo, añades una cláusula por cada uno:

```python
for other in literales_del_valor[3]:
    if other != lit and not assignment.is_false(other):
        if not control.add_clause([-lit, -other]) or not control.propagate():
            return
```

Con `lit` verdadero, la cláusula `¬lit ∨ ¬other` solo se puede satisfacer haciendo falso `other`: es **unitaria**. `control.propagate()` le pide a clasp que haga esa deducción ahora y propague sus consecuencias. Como `add_clause`, devuelve `False` si hay que parar.

La cláusula no es solo un medio para forzar un valor: es la **razón** de esa deducción. Cuando más tarde haya un conflicto, clasp recorrerá las razones hacia atrás para averiguar qué decisiones lo causaron y aprender una cláusula. Por eso la razón tiene que ser **correcta**: debe seguirse lógicamente de tu restricción. Una razón inventada produce cláusulas aprendidas falsas y modelos que desaparecen sin explicación.

### Otras herramientas de `PropagateControl`

| método | para qué |
|---|---|
| `add_nogood(lits)` | equivale a `add_clause([-l for l in lits])`; a veces se lee mejor |
| `add_clause(c, tag=True)` | la cláusula solo vale durante el `solve` actual (útil en multi-shot) |
| `add_clause(c, lock=True)` | la cláusula no se borra en la limpieza periódica de aprendidas |
| `add_literal()` | crea un literal nuevo, **volátil**: solo existe en este hilo y en este `solve` |

## Cuánto se gana

La misma restricción all-different sobre una asignación de 5 ítems a 5 valores, enumerando los 120 modelos en un hilo con clingo 5.8:

```text
estrategia                              conflictos   decisiones
restricción nativa en ASP                    17           136
check sobre asignaciones totales            108           489
propagate que solo detecta conflictos        72           377
propagate que además deduce                   4           123
```

El propagador que deduce supera incluso a la restricción nativa en conflictos, porque razona sobre el valor completo de una vez. En tiempo de reloj, la versión nativa sigue ganando en problemas pequeños: cada llamada cruza de C a Python. La ventaja aparece cuando la restricción no se puede escribir en ASP o su grounding sería enorme.

## Un invariante para depurar

Un propagador incremental tiene un invariante fácil de enunciar: **tu estado debe ser función de la asignación actual de ese hilo**. Si el valor 3 figura como ocupado por `lit`, entonces `lit` tiene que ser verdadero ahora mismo.

Los tests de este ejercicio comprueban exactamente eso después de cada `propagate`. Si fallan con «estado obsoleto», tu `undo` no está borrando lo que debe, o lo borra del hilo equivocado.

## Errores frecuentes

| síntoma | causa |
|---|---|
| `propagate` nunca se llama | no añadiste vigilancias en `init` |
| nunca recibes el aviso de que un literal se hizo falso | vigilas `lit`, no `-lit` |
| modelos correctos con un hilo, incorrectos con varios | estado compartido entre hilos |
| «estado obsoleto»: un valor sigue ocupado tras retroceder | `undo` no borra, o borra solo una parte de `changes` |
| `undo` borra la ocupación de otro literal | no comprobaste que la entrada pertenece al literal que deshaces |
| el proceso muere sin traza al retroceder | excepción dentro de `undo` |
| desaparecen modelos válidos | una cláusula de razón que no se sigue de tu restricción |

## Para seguir

- Referencia de `clingo.propagator`: <https://potassco.org/clingo/python-api/5.8/clingo/propagator.html>
- `Assignment` y `Trail`: misma página, secciones homónimas.
- *Theory Solving Made Easy with Clingo 5* (ICLP 2016) describe el bucle de propagación y el papel de `undo`.
- La carpeta de ejemplos del repositorio de clingo incluye propagadores escritos con esta interfaz: <https://github.com/potassco/clingo/tree/master/examples/clingo>
