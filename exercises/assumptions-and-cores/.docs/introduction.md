# Suposiciones y núcleos

Imagina un configurador de portátiles. El usuario marca «tarjeta gráfica», luego «ultrafino», y la aplicación tiene que responder al instante si esa combinación existe. Y si no existe, decirle **por qué**: «la gráfica no cabe en el chasis ultrafino», no «UNSATISFIABLE».

Las dos mitades de ese problema tienen nombre en clingo. Preguntar «¿hay solución si además se cumple esto?» se hace con **suposiciones** (*assumptions*). Averiguar qué suposiciones son las culpables de un «no» se hace con **núcleos insatisfacibles** (*unsatisfiable cores*). Este ejercicio va de las dos cosas y de lo que ninguna de ellas hace por sí sola: dar una explicación mínima.

## Suposiciones: «¿y si…?» sin tocar el programa

```python
ctl.solve(assumptions=[(clingo.Function("gpu"), True),
                       (clingo.Function("slim"), True)])
```

Una suposición fija el valor de un átomo **solo durante esa llamada a `solve`**. Lo que pides es: «busca un answer set en el que `gpu` y `slim` sean verdaderos». Si existe, `SAT`; si no, `UNSAT`. Cuando `solve` termina, la suposición desaparece: la siguiente llamada vuelve a ver el programa original.

Comparado con la alternativa obvia, que sería añadir `:- not gpu.` y volver a hacer el grounding:

| | añadir restricciones | suposiciones |
|---|---|---|
| ¿hace falta volver a hacer el grounding? | sí, o un Control nuevo | no |
| ¿el cambio persiste? | sí | solo durante ese `solve` |
| ¿se conservan las cláusulas aprendidas? | no, si creas otro Control | sí, mismo solver |
| ¿se puede explicar un fallo? | no | sí, con el núcleo |

Para muchas consultas sobre el mismo programa, las suposiciones son la herramienta natural: un grounding y cien `solve`. Clasp conserva entre llamadas lo que aprendió en las anteriores, de modo que las consultas sucesivas suelen ser más rápidas que la primera.

### Cómo lo hace clasp

El solver de clasp es un CDCL: toma decisiones («supongamos que `x` es verdadero»), propaga sus consecuencias y, si llega a un conflicto, analiza la causa, aprende una cláusula y retrocede. Las suposiciones se integran en ese esquema como **decisiones forzadas que se toman antes que ninguna otra**:

```text
nivel 1   gpu  = verdadero   ← suposición
nivel 2   slim = verdadero   ← suposición
──────────────────────────────────────────────── a partir de aquí, búsqueda normal
nivel 3   touch = falso      ← decisión de clasp
...
```

Si la búsqueda acaba en un conflicto que solo depende de los niveles de las suposiciones, no hay manera de arreglarlo sin deshacer alguna, y la respuesta es `UNSAT`. El análisis de ese último conflicto dice exactamente qué suposiciones intervinieron. Ese subconjunto es el núcleo.

## Dos formas de escribir una suposición

`assumptions` acepta una secuencia que mezcla libremente dos formatos:

| formato | ejemplo | significado |
|---|---|---|
| `(Symbol, bool)` | `(Function("a"), False)` | el átomo `a` es falso |
| `int` | `-7` | el literal de programa `-7`, es decir, *not* el átomo 7 |

La forma simbólica es cómoda. La forma entera es la que usa clingo internamente, y es la que recibirás de vuelta en los núcleos. Para pasar de un símbolo a su literal:

```python
atom = ctl.symbolic_atoms[clingo.Function("a")]   # SymbolicAtom o None
literal = atom.literal                            # entero positivo
negated = -atom.literal                           # literal de "not a"
```

### La trampa del átomo que no existe

Esto es lo más importante del ejercicio. Mira lo que pasa con un átomo que no aparece en el programa:

```python
ctl = clingo.Control(["0"])
ctl.add("{a; b; c}. :- a, b.")
ctl.ground()
ctl.solve(assumptions=[(clingo.Function("fantasma"), False)], on_model=print)
```

`fantasma` es falso en cualquier caso, así que la suposición no debería cambiar nada: esperas los seis answer sets. Con clingo 5.8 salen solo dos, `a` y `a c`. Y suponiendo `fantasma` verdadero, que debería dar `UNSAT`, salen cuatro modelos.

El motivo está en el código de la propia API de Python. Para convertir `(símbolo, valor)` en un literal, busca el símbolo en la tabla de átomos y, si no lo encuentra, usa el literal `-1`:

```python
atom = self.symbolic_atoms[lit[0]]
slit = -1 if atom is None else atom.literal
```

La idea es que el literal `1` sea siempre verdadero y `-1`, siempre falso. Eso funciona cuando el literal `1` pertenece a un hecho, algo que suele ocurrir en programas con hechos. Pero en `{a; b; c}.` no hay hechos, y el literal `1` es el de `a`. Tu suposición sobre `fantasma` se convierte, sin aviso, en una suposición sobre `a`:

| suposición | se traduce a | resultado |
|---|---|---|
| `(fantasma, True)` | `-1`, es decir, *not a* | modelos sin `a` |
| `(fantasma, False)` | `1`, es decir, *a* | modelos con `a` |

Si el programa tiene un hecho con el literal `1`, el comportamiento coincide con el esperado: suponer `fantasma` verdadero da `UNSAT`, y suponerlo falso no cambia nada. El mismo código da resultados correctos o incorrectos según un detalle de numeración que no controlas.

La solución es no dejar nunca que un símbolo inexistente llegue a `assumptions`:

```python
atom = ctl.symbolic_atoms[symbol]
if atom is None:
    if value:
        ...   # imposible: el átomo no existe, así que no puede ser verdadero
    else:
        ...   # ya es falso: no hace falta suponer nada
```

Lo mismo vale para un átomo que **sí** escribiste pero que gringo eliminó por no poder derivarse nunca: tampoco está en la tabla.

## Núcleos: el porqué de un UNSAT

```python
cores = []
result = ctl.solve(assumptions=lits, on_core=lambda core: cores.append(list(core)))
```

Cuando el resultado es `UNSAT`, clingo llama a `on_core` con una lista de **literales de programa**: el subconjunto de suposiciones que provocó el fallo. Si el resultado es `SAT`, `on_core` no se llama. Con un handle, el mismo dato está en `handle.core()`, que devuelve `[]` si la búsqueda fue satisfacible.

```text
programa:     {a; b; c; d}.   :- a, b.   :- c, not d.
literales:    a=1  b=2  c=3  d=4

suposiciones  [a, b]                →  núcleo [1, 2]       = a, b
suposiciones  [c, not d]            →  núcleo [3, -4]      = c, not d
suposiciones  [a, c, not d, b]      →  núcleo [1, 3, -4]   = a, c, not d   ← ¡no es mínimo!
```

Para mostrar un núcleo a una persona tienes que traducir los literales de vuelta a símbolos. La tabla de átomos se puede recorrer:

```python
names = {}
for atom in ctl.symbolic_atoms:
    names[atom.literal] = str(atom.symbol)
    names[-atom.literal] = "not " + str(atom.symbol)
```

### El núcleo vacío

Si el programa es insatisfacible **por sí solo**, sin ninguna suposición, el núcleo es la lista vacía. Tiene todo el sentido: ninguna suposición tiene la culpa. Distingue este caso del `SAT`, en el que no hay núcleo en absoluto.

## Los núcleos no son mínimos

Fíjate en el tercer ejemplo de arriba. Las suposiciones `[a, c, not d, b]` contienen **dos** conflictos independientes: `a` con `b`, y `c` con `not d`. El núcleo devuelto, `a, c, not d`, es correcto (esas tres suposiciones juntas son insatisfacibles), pero contiene una de más: `a` no hace falta para el conflicto entre `c` y `not d`.

clasp no garantiza núcleos mínimos. Garantiza solo que el núcleo sea un subconjunto insatisfacible de las suposiciones. Qué subconjunto sale depende de en qué orden se tomaron las decisiones y de cómo se propagaron, cosa que puede cambiar con la versión o con la configuración.

Un núcleo es **mínimo** (en la literatura, un MUS, *minimal unsatisfiable subset*) cuando quitar cualquiera de sus elementos lo vuelve satisfacible. Es lo que quieres enseñar a un usuario: todo lo que hay en la explicación es necesario.

### Minimizar por eliminación

El algoritmo más sencillo prueba a quitar cada elemento:

```text
pendientes  = núcleo inicial
necesarios  = []
mientras queden pendientes:
    x = saca el primero de pendientes
    si (necesarios + pendientes) es insatisfacible:
        x sobraba; además, quédate solo con los pendientes del nuevo núcleo
    si no:
        x es necesario → añádelo a necesarios
```

Dos observaciones lo hacen correcto y eficiente:

1. **Lo que es necesario sigue siéndolo.** Si sin `x` el conjunto era satisfacible, cualquier subconjunto sin `x` también lo es. No hace falta volver a comprobar los necesarios.
2. **Cada llamada insatisfacible da un núcleo gratis.** Ese núcleo puede ser más pequeño que el candidato, y entonces descarta varios elementos de golpe.

En el peor caso son tantas llamadas a `solve` como elementos tenga el núcleo inicial. Como todas usan el mismo Control con suposiciones distintas, no hay que repetir el grounding, y clasp reaprovecha lo aprendido. Existen algoritmos más listos, como QuickXplain, que divide el conjunto por mitades, pero la eliminación ya basta en la mayoría de casos interactivos.

Un MUS no es único: en el ejemplo, tanto `{a, b}` como `{c, not d}` son mínimos, y cuál encuentres depende del orden. Lo que sí garantiza el algoritmo es que nada de lo que devuelve sobra.

## Suposiciones y optimización: `on_unsat`

`solve` tiene otro callback con un nombre parecido, `on_unsat`, que no tiene que ver con los núcleos de las suposiciones. Lo usan las estrategias de optimización guiadas por núcleos (`--opt-strategy=usc`) para informar de **cotas inferiores** del coste a medida que las demuestran. Si no estás optimizando con esa estrategia, no se llama.

## Errores frecuentes

| síntoma | causa |
|---|---|
| resultados absurdos al suponer un átomo inexistente | clingo lo tradujo al literal `-1`, que puede ser el de otro átomo |
| `AttributeError: 'NoneType' object has no attribute 'literal'` | buscaste un átomo inexistente en `symbolic_atoms` |
| la explicación incluye restricciones irrelevantes | los núcleos de clasp no son mínimos; minimízalos |
| `on_core` nunca se llama | el resultado fue `SAT` |
| el núcleo es `[]` | el programa es insatisfacible sin suposiciones |
| la segunda consulta da un resultado raro | estás reutilizando literales calculados para otro Control |
| las consultas son lentas | creas un Control nuevo por consulta en lugar de reutilizar uno |

## Para seguir

- Referencia de `Control.solve` (parámetros `assumptions`, `on_core`, `on_unsat`): <https://potassco.org/clingo/python-api/5.8/clingo/control.html>
- Referencia de `SymbolicAtoms` y `SolveHandle.core`: <https://potassco.org/clingo/python-api/5.8/clingo/symbolic_atoms.html> y <https://potassco.org/clingo/python-api/5.8/clingo/solving.html>
- Junker, *QuickXplain: Preferred Explanations and Relaxations for Over-Constrained Problems* (AAAI 2004), para el algoritmo de divide y vencerás.
- Experimento recomendado: en el configurador de los tests, cambia el orden de las suposiciones antes de minimizar y observa cómo cambia el MUS que obtienes.
