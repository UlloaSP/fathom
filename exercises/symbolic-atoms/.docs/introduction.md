# La tabla de átomos

Entre el texto que escribes y los modelos que salen hay un paso intermedio que normalmente no ves: el programa ground. `ctl.symbolic_atoms` es una ventana a una parte de ese paso, la **tabla de átomos** del grounder. Es la lista de todos los átomos que gringo instanció, con la información que tiene sobre cada uno: si es un hecho, si es externo y qué número le asignó en el solver.

Esa tabla responde preguntas que ningún modelo puede responder: qué ha simplificado el grounder, qué átomo corresponde a cada literal y qué átomos podrían llegar a ser verdaderos. Los propagadores, el backend y los núcleos insatisfacibles del resto del track dependen de ella.

## Qué hay en la tabla y qué no

La tabla contiene los átomos que **sobrevivieron** al grounding. No son los átomos verdaderos de un modelo, ni los que muestra `#show`. Son los que, después de que gringo simplificara todo lo que podía, todavía pueden ser verdaderos en algún modelo.

```asp
p(1..3).
r(X) :- p(X), X > 1.
s :- not t.
{ a }.
b :- a.
c :- d.
#show a/0.
```

| átomo | ¿en la tabla? | por qué |
|---|---|---|
| `p(1)`, `p(2)`, `p(3)` | sí, hechos | están escritos como hechos |
| `r(2)`, `r(3)` | sí, **hechos** | gringo evaluó la regla entera: sus cuerpos solo contienen hechos y una comparación |
| `r(1)` | no | la comparación `1 > 1` es falsa durante el grounding |
| `s` | sí, **hecho** | `t` no tiene reglas, así que `not t` es cierto y `s` queda demostrado |
| `a`, `b` | sí, no hechos | dependen de una elección; tiene que decidirlo el solver |
| `c` | no | `d` no tiene reglas, así que `c` nunca puede ser cierto |
| `t`, `d` | no | nunca aparecen en una cabeza |

`#show` no cambia nada de esto. Filtra la salida de los modelos, no el programa.

La regla general es que gringo hace todo lo que puede **sin buscar**. Lo que se deduce siguiendo las reglas hacia delante, sin elegir nada, queda resuelto antes de que el solver empiece. Lo que depende de una elección queda abierto, como `a` y `b`.

## La interfaz

`ctl.symbolic_atoms` devuelve un objeto `SymbolicAtoms`, que se comporta como una colección de solo lectura:

```python
atoms = ctl.symbolic_atoms

len(atoms)                               # número de átomos
for atom in atoms: ...                   # cada uno es un SymbolicAtom
Function("a") in atoms                   # ¿está instanciado?
atoms[Function("a")]                     # SymbolicAtom o None
atoms.signatures                         # [(nombre, aridad, positivo), ...]
atoms.by_signature("p", 1)               # solo los átomos de p/1
atoms.by_signature("p", 1, False)        # solo los de -p/1
```

Y cada `SymbolicAtom` tiene:

| atributo | qué es |
|---|---|
| `symbol` | el átomo como `Symbol` |
| `literal` | su número en el solver, un entero positivo |
| `is_fact` | si el grounder (o una limpieza posterior) lo dio por cierto |
| `is_external` | si es un externo que todavía no se ha liberado ni definido |
| `match(nombre, aridad)` | atajo para comprobar la firma del átomo |

### `[]` devuelve `None`, no lanza `KeyError`

```python
>>> atoms[Function("noexiste")]
None
```

Parece un diccionario, pero no se comporta como tal ante una clave ausente. Si escribes `atoms[sym].literal` con un átomo que no está, obtendrás `AttributeError: 'NoneType' object has no attribute 'literal'`, un mensaje lejos del problema real. Comprueba antes con `in` o con `is None`.

## Firmas: lo que el programa nombra

`signatures` es la lista de **predicados** que el grounder ha visto. Cada uno aparece como `(nombre, aridad, positivo)`, donde `positivo` es `False` para la negación clásica (`-p(1)`). Lo interesante es que una firma puede estar en la lista sin tener ningún átomo:

```asp
p(1..3).
s(X) :- p(X), X > 5.      % ningún X cumple X > 5
u :- v.                   % v nunca aparece en una cabeza
```

```python
>>> ctl.symbolic_atoms.signatures
[('p', 1, True), ('s', 1, True), ('v', 0, True), ('u', 0, True)]
>>> [str(a.symbol) for a in ctl.symbolic_atoms]
['p(1)', 'p(2)', 'p(3)']
```

`s/1`, `u/0` y `v/0` aparecen en el programa, pero el grounding no dejó ningún átomo con esas firmas. Las firmas vacías son una pista excelente para depurar. Si un predicado que esperabas usar tiene firma pero no átomos, algo en sus reglas impide que se instancie: una errata en otro predicado, una comparación imposible o una dependencia de un átomo sin reglas.

Una curiosidad: las firmas de `#show p/n.` **no** se añaden a la lista. Solo cuentan las que aparecen en reglas.

## Literales: el nombre del átomo para el solver

clasp no trabaja con símbolos sino con variables numeradas. `literal` es el número que identifica al átomo en el solver:

```python
>>> ctl.add("{ a; b }. #external e.")
>>> ctl.ground()
>>> [(str(x.symbol), x.literal) for x in ctl.symbolic_atoms]
[('a', 2), ('b', 3), ('e', 1)]        # los números concretos pueden variar
```

- Es siempre positivo. El literal negativo `-lit` representa la negación del átomo.
- Los números dependen del orden en que gringo instanció las cosas. No los escribas a mano ni los compares entre ejecuciones con programas distintos.
- También los hechos tienen literal.

Los literales son el idioma común de las partes avanzadas de la API:

| dónde | qué recibes o das |
|---|---|
| `Control.assign_external` | puede recibir un literal en vez de un símbolo |
| `Control.solve(assumptions=...)` | acepta literales enteros |
| `on_core` | te da una lista de literales |
| backend (nivel 7) | creas átomos y recibes sus literales |
| propagadores (nivel 10) | todo funciona con literales |

Para pasar de un literal a su átomo, recorre la tabla y construye un diccionario `{literal: símbolo}`. Para pasar de un átomo a su literal, usa `atoms[símbolo].literal`.

## La tabla está viva

`ctl.symbolic_atoms` no es una copia: es una vista sobre el estado actual del `Control`. Cambia en dos momentos:

```text
   ground         solve           cleanup / siguiente ground
 ─────────▶ tabla ───────▶ tabla ─────────────────────────▶ tabla actualizada
            nueva        (igual)                           - falsos eliminados
                                                           - nuevos hechos
                                                           - átomos del nuevo paso
```

`solve` no cambia la tabla. Pero después de resolver, el solver sabe cosas que el grounder no sabía: qué átomos son ciertos o falsos en **todos** los modelos. `Control.cleanup()` traslada esa información a la tabla:

```asp
{ a }.
b :- a.
:- not a.
```

| momento | hechos en la tabla |
|---|---|
| justo tras `ground` | ninguno: `a` viene de una elección |
| tras `solve` y `cleanup` | `a` y `b`: el solver demostró que `a` es obligatorio, y `b` lo sigue |

Y los átomos que el solver demuestra falsos desaparecen. Con `{ p(1..3) }. :- p(2).`, tras resolver y limpiar, `p(2)` ya no está.

No todo lo que el solver “sabe” llega a la tabla. Con `{ a }. b :- a. b :- not a.`, `b` es cierto en todos los modelos, pero solo por casos: cierto si `a`, cierto si no `a`. La limpieza solo usa lo que el solver ha fijado en el nivel superior de la búsqueda, sin suponer nada, y ahí `b` no está fijado. Sigue sin ser un hecho.

Recuerda de `program-parts` que, con la limpieza automática activada (el valor por defecto), esto mismo ocurre solo al empezar el siguiente `ground`. Llamar a `cleanup()` a mano entre `solve` y el siguiente paso adelanta el efecto.

## La misma tabla en otros sitios

No solo `Control` tiene `symbolic_atoms`. Encontrarás la misma tabla en:

- `SolveControl.symbolic_atoms`, accesible desde `model.context` dentro de `on_model`;
- `PropagateInit.symbolic_atoms`, en la inicialización de un propagador, donde la usarás para traducir átomos a literales y decidir qué vigilar.

La interfaz es idéntica en los tres casos.

## Errores frecuentes

| síntoma | causa |
|---|---|
| `'NoneType' object has no attribute 'literal'` | buscaste con `[]` un átomo que no está instanciado |
| un átomo que “debería estar” no aparece | gringo lo simplificó: su cuerpo era imposible durante el grounding |
| una regla con elecciones aparece como hecho | no tenía elecciones de verdad: todo su cuerpo se resolvió en el grounding |
| `by_signature("p", 1)` no devuelve `-p(1)` | la negación clásica es otra firma: pasa `positive=False` |
| un hecho que el solver ya demostró no figura como hecho | todavía no hubo limpieza; llama a `cleanup()` o espera al siguiente `ground` |
| los literales cambian entre ejecuciones | dependen del orden de instanciación; no los fijes en el código |

## Para seguir

- Referencia de `clingo.symbolic_atoms`: <https://potassco.org/clingo/python-api/5.8/clingo/symbolic_atoms.html>
- Referencia de `Control.cleanup`: <https://potassco.org/clingo/python-api/5.8/clingo/control.html>
- Experimento recomendado: escribe un programa de coloreado de grafos, instancia y compara `len(ctl.symbolic_atoms)` con el número de átomos del modelo. La diferencia es el espacio que el solver tiene que explorar.
