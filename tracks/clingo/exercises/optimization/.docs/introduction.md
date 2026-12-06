# Optimización

Muchos problemas reales no preguntan “¿hay solución?”, sino “¿cuál es la mejor?”: el horario con menos huecos, la ruta más corta, la mochila más valiosa. En ASP eso se expresa añadiendo **sentencias de optimización** a un programa normal. Los answer sets siguen siendo los mismos; lo único que cambia es que ahora tienen un precio, y clingo busca el más barato.

Desde la API, la optimización parece casi invisible: los mismos `solve` y `on_model` de siempre. Pero el significado de cada modelo cambia, y con él lo que significa “el último”, “el primero” y “terminé”. Este ejercicio explica qué hace clasp por debajo para que puedas interpretar lo que ves.

## Tres formas de decir lo mismo

```asp
#minimize { 3,x : a; 2,y : b }.     % sentencia de minimización
#maximize { 5,z : c }.              % sentencia de maximización
:~ d. [4@1, w]                      % restricción débil
```

Las tres se traducen a la misma cosa: un conjunto de **tuplas ponderadas** con una condición. Cada tupla tiene la forma `peso@prioridad, términos…`:

| sintaxis | tupla resultante | condición |
|---|---|---|
| `#minimize { 3,x : a }` | `3@0, x` | `a` |
| `#maximize { 5,z : c }` | `-5@0, z` | `c` |
| `:~ d. [4@1, w]` | `4@1, w` | `d` |

`#maximize` no existe para el solver: se convierte en una minimización con el peso negado. Por eso, al maximizar, **`model.cost` sale negativo**. Si maximizas un valor de 15, el coste que verás es `[-15]`.

La prioridad, si no la escribes, es `0`.

## La trampa de las tuplas

El coste de un modelo **no** es la suma de los pesos de los elementos cuya condición se cumple. Es la suma de los pesos de las **tuplas distintas** cuya condición se cumple. Si dos elementos generan la misma tupla, cuenta una sola vez:

```asp
a. b.
#minimize { 1 : a; 1 : b }.        % coste 1, no 2: las dos tuplas son "1"
#minimize { 1,a : a; 1,b : b }.    % coste 2: las tuplas son "1,a" y "1,b"
```

Lo mismo con restricciones débiles: `:~ a. [1@2]` y `:~ b. [1@2]` generan la misma tupla `1@2`. Si `a` y `b` son verdaderos a la vez, el coste en la prioridad 2 es 1.

Es la semántica de conjuntos de los agregados de ASP, y casi siempre se olvida en el peor caso: dos objetos de una mochila con el mismo valor.

```asp
#maximize { V : take(N), value(N,V) }.     % mal: dos objetos de valor 5 suman 5
#maximize { V,N : take(N), value(N,V) }.   % bien: la N hace única cada tupla
```

La regla práctica: **añade a la tupla las variables que identifican al elemento.**

## Prioridades y orden lexicográfico

Con varias prioridades, el coste es un vector, y `model.cost` lo da **de mayor a menor prioridad**. `model.priority` dice qué prioridad corresponde a cada posición:

```asp
{ a; b; c }.
:- not a, not b.
:~ a. [1@2, a]
:~ b. [1@2, b]
:~ c. [3@1]
:~ not c. [1@1]
```

```text
modelo {a}      cost = [1, 1]   priority = [2, 1]
modelo {a, c}   cost = [1, 3]   priority = [2, 1]
modelo {a, b}   cost = [2, 1]   priority = [2, 1]
```

Los vectores se comparan lexicográficamente: un modelo es mejor si gana en la prioridad más alta, y solo si empata ahí se mira la siguiente. `[1, 3]` es mejor que `[2, 1]`: ningún ahorro en una prioridad baja compensa un euro de más en una alta. Las listas de Python se comparan exactamente igual, así que `model.cost < mejor_coste` funciona sin código adicional.

## Cómo optimiza clasp

Por defecto, clasp usa una estrategia de **ramificación y poda** guiada por modelos:

```text
  busca un modelo ──▶ coste c₁ ──▶ añade "coste < c₁" ──▶ busca otro ──▶ coste c₂ ──▶ …
                                                                                 │
                       insatisfacible con "coste < cₖ" ◀───────────────────────────┘
                       ⇒ cₖ es óptimo (optimality proven)
```

Cada modelo nuevo es estrictamente mejor que el anterior, porque la restricción que se acaba de añadir prohíbe todo lo que no lo sea. La búsqueda termina cuando ya no existe un modelo mejor, y ese fracaso final es la **demostración** de optimalidad. Por eso:

- `on_model` se llama una vez por cada **mejora**, no una vez por cada answer set.
- El último modelo reportado es el óptimo, pero **cuando se reporta todavía no se sabe**. La demostración llega después, cuando la búsqueda falla.
- Si interrumpes la búsqueda a medias, el último modelo es la mejor solución encontrada hasta ese momento, sin garantía. Es lo que se llama un algoritmo *anytime*.

Para el problema de la mochila de los tests, la traza de costes es algo así:

```text
[0] → [-4] → [-5] → [-6] → [-9] → [-12] → [-13] → [-14] → [-15]
```

La secuencia concreta depende de las heurísticas. Que sea estrictamente decreciente, no.

Existe una estrategia alternativa, `--opt-strategy=usc`, guiada por núcleos insatisfacibles: empieza por la cota optimista y la va relajando. En la mochila encuentra `[-15]` como primer y único modelo. Es mucho mejor en algunos problemas y mucho peor en otros.

## `optimality_proven` y `exhausted`

| dónde | qué significa |
|---|---|
| `model.optimality_proven` | este modelo concreto tiene coste demostradamente óptimo |
| `result.exhausted` (en modo `opt`) | la búsqueda terminó, así que el último modelo es óptimo |

En el modo por defecto, `optimality_proven` es `False` **en todos los modelos, incluido el óptimo**, porque cuando se reporta el óptimo aún no está demostrado. Para saber si el último modelo es óptimo, mira el `SolveResult`: si `exhausted` es `True`, lo es.

Con optimización tampoco hace falta pedir `"0"` modelos: clingo cambia el límite por defecto a “sin límite” en cuanto hay sentencias de optimización, para poder llegar al óptimo.

## Modos de optimización

`--opt-mode` decide qué hace clasp con las sentencias de optimización:

| modo | qué enumera | `optimality_proven` |
|---|---|---|
| `opt` (por defecto) | modelos cada vez mejores hasta el óptimo | siempre `False` |
| `optN` | primero lo de `opt`; después, **todos** los modelos óptimos | `True` en la segunda fase |
| `enum,cota` | todos los modelos con coste menor o igual que `cota` | `False` |
| `ignore` | todos los answer sets, sin mirar costes | `False` |

### `optN` en detalle

`optN` funciona en dos fases. Primero optimiza como `opt`. Cuando demuestra el óptimo, vuelve a enumerar todos los modelos con ese coste exacto, y **cada uno llega con `optimality_proven = True`**. Dos detalles que conviene conocer:

- El primer óptimo aparece **dos veces**: una al final de la primera fase, sin demostrar, y otra al principio de la segunda, ya demostrado.
- `model.number` **vuelve a empezar en 1** al comenzar la segunda fase.

```text
número  coste  proven  átomos
  1     [1,1]  False   b         ← fase 1: mejora, todavía sin demostrar
  1     [1,1]  True    b         ← fase 2: se repite, ahora demostrado
  2     [1,1]  True    a
```

Para recoger todos los óptimos sin duplicados, quédate solo con los modelos que tienen `optimality_proven` a `True`.

### Cotas

Tanto `opt` como `enum` aceptan una cota inicial después de una coma, con un número por prioridad, de mayor a menor: `--opt-mode=enum,1,3`. En `enum`, la cota es obligatoria. Sin ella, clingo avisa con `opt-mode=enum: No bound given, optimize statement ignored.` y enumera todos los answer sets como si no hubiera optimización.

En `opt`, una cota inicial poda la búsqueda desde el principio: `--opt-mode=opt,-20` en la mochila da `UNSAT`, porque no hay ninguna solución con valor 20 o más.

## Errores frecuentes

| síntoma | causa |
|---|---|
| el coste es menor de lo esperado | tuplas repetidas: añade variables a la tupla |
| el coste sale negativo | estás maximizando; el solver minimiza el negativo |
| `optimality_proven` siempre `False` | estás en modo `opt`; mira `result.exhausted` o usa `optN` |
| en `optN` sale un óptimo repetido | es la primera fase; filtra por `optimality_proven` |
| `enum` devuelve todos los modelos | no diste cota |
| el “óptimo” cambia entre ejecuciones | había empates; existen varios óptimos y te quedas con el último encontrado |
| `cost` es `[]` | el programa no tiene sentencias de optimización, o usas `--opt-mode=ignore` |

## Para seguir

- Referencia de `Model.cost`, `Model.priority` y `Model.optimality_proven`: <https://potassco.org/clingo/python-api/5.8/clingo/solving.html>
- *Potassco User Guide*, secciones sobre sentencias de optimización y opciones de clasp (`--opt-mode`, `--opt-strategy`): <https://github.com/potassco/guide/releases>
- Experimento recomendado: ejecuta la mochila de los tests con `python -m clingo --opt-strategy=bb` y luego con `--opt-strategy=usc`, y compara la línea `Optimization:` de cada `Answer`.
