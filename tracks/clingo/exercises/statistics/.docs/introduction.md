# Estadísticas

Cada vez que clingo resuelve, clasp va contando: cuántas decisiones toma, cuántos conflictos encuentra, cuántos reinicios hace, cuántos átomos y reglas recibió del grounder, cuánto tardó cada fase. En la terminal ves un resumen al final de cada ejecución, y con `--stats` el informe completo. Desde Python, todo eso está en `Control.statistics`.

Las estadísticas sirven para tres cosas. Para **entender** un programa: cuántas reglas genera tu codificación y dónde se va el tiempo. Para **comparar** configuraciones: una heurística que reduce los conflictos a la mitad suele ser mejor. Y para **publicar** tus propias métricas en el mismo informe que las de clasp, cosa que harás en la tarea 4.

## Qué devuelve `ctl.statistics`

En clingo 5.8, `ctl.statistics` es un `dict` de Python normal, con diccionarios y listas anidados y valores `float`. Internamente, clasp guarda las estadísticas en un árbol de nodos (mapas, arrays y valores) muy parecido al de la configuración del ejercicio anterior. El envoltorio de Python lo recorre entero y lo convierte en estructuras nativas.

```python
ctl = clingo.Control(["0"])
ctl.add("{a; b; c}. :- a, b.")
ctl.ground()
ctl.solve()
stats = ctl.statistics
list(stats)          # ['problem', 'solving', 'summary', 'user_step', 'user_accu']
```

La estructura en el nivel por defecto:

```text
statistics
├── summary
│   ├── call            0.0         número de llamada a solve (empieza en 0)
│   ├── result          1.0         0 = UNKNOWN, 1 = SAT, 2 = UNSAT
│   ├── exhausted       1.0         1.0 si se recorrió todo el espacio de búsqueda
│   ├── models
│   │   ├── enumerated  6.0
│   │   └── optimal     0.0
│   ├── costs           []          costes del mejor modelo, por prioridad
│   ├── lower           []          cotas inferiores probadas
│   ├── concurrency     1.0         hilos usados
│   ├── winner          0.0         hilo que terminó la búsqueda
│   ├── signal          0.0
│   └── times
│       ├── total, cpu, solve, sat, unsat
├── problem
│   ├── lp              programa lógico acumulado (atoms, rules, bodies, sccs, eqs...)
│   ├── lpStep          lo mismo, solo del último paso
│   └── generator       variables y restricciones que recibió el solver
├── solving
│   └── solvers         choices, conflicts, conflicts_analyzed, restarts...
├── user_step           tus estadísticas del último solve
└── user_accu           tus estadísticas acumuladas
```

### Todo es `float`

Igual que en la configuración todo era una cadena, aquí todo es un número de coma flotante: `models.enumerated` es `6.0`, `exhausted` es `1.0`, `result` es `1.0`. clasp guarda todos los valores como `double`, incluidos los contadores y los indicadores. Si los quieres como `int`, `bool` o texto, conviértelos tú. En particular, `result` es un código que debes traducir:

| `summary.result` | significado | `SolveResult` equivalente |
|---|---|---|
| `0.0` | UNKNOWN | `result.unknown` |
| `1.0` | SAT | `result.satisfiable` |
| `2.0` | UNSAT | `result.unsatisfiable` |

UNKNOWN aparece cuando la búsqueda se corta antes de decidir, por ejemplo con `solve.solve_limit` o con una interrupción.

### Qué es determinista y qué no

Los contadores **del problema** (`problem.lp.atoms`, `problem.lp.rules`) dependen solo del programa y de la versión de clingo. Los de **la búsqueda** (`choices`, `conflicts`, `restarts`) dependen de la heurística, de la semilla, del número de hilos y del orden en que el sistema operativo planifica los hilos. Y los **tiempos** cambian en cada ejecución. Un test que compare tiempos o número exacto de conflictos fallará tarde o temprano; compara estructura, tipos y cantidades del problema.

## `problem.lp` frente a lo que escribiste

`problem.lp.rules` no cuenta las reglas de tu fichero, sino las que **llegan al solver** después del grounding y la simplificación. Para `{a; b; c}. :- a, b.` el contador da `2`: una regla de elección y una restricción. Un programa determinista puede quedarse en cero reglas porque gringo lo resuelve entero, como viste en `hello-control`.

`lp` es el acumulado de todos los pasos y `lpStep` solo el del último. En un solo paso coinciden. En resolución multi-shot sirven para ver cuánto añadió cada `ground`:

```python
ctl.add("{a}.")
ctl.ground(); ctl.solve()
ctl.solve()                                  # sin nuevo grounding
ctl.statistics["problem"]["lpStep"]["rules"] # 0.0
ctl.statistics["problem"]["lp"]["rules"]     # 1.0
```

## Niveles de detalle

Por defecto, clingo recoge un conjunto básico. La opción `stats` (la hoja de configuración del ejercicio anterior, o `--stats` en el constructor) amplía el informe:

| nivel | cómo se activa | qué se añade |
|---|---|---|
| 0 | por defecto | `summary`, `problem`, `solving.solvers` |
| 1 | `--stats` o `configuration.stats = "1"` | `accu` (acumulado de todas las llamadas) y `solving.solvers.extra` (aprendizaje, borrado de nogoods, saltos...) |
| 2 | `--stats=2` | además `solving.solver`: una lista con un bloque por hilo |

Con `--stats=2 -t2`, `stats["solving"]["solver"]` es una lista de dos diccionarios, uno por hilo. `solving.solvers` (plural) es la suma de todos los hilos; `solving.solver` (singular) es el desglose. Es fácil confundirlos.

Como la opción vive en la configuración, puedes fijarla después de crear el `Control`, siempre antes de `solve`.

## Cuándo están disponibles

- **Antes del primer `solve`**, `ctl.statistics` devuelve un árbol con los contadores a cero y sin `user_step` ni `user_accu`. En clingo 5.8, `times.total` sale con un valor absurdo en ese momento (del orden de 10¹⁰ segundos): no lo uses.
- **Durante la búsqueda**, por ejemplo dentro de `on_model`, acceder lanza `RuntimeError: statistics not (yet) available`.
- **Después de cada `solve`**, el árbol refleja esa llamada.

### Una instantánea cacheada

Leer `ctl.statistics` dos veces seguidas devuelve **el mismo objeto**: el envoltorio lo construye una vez y lo guarda hasta el siguiente `solve`. Tiene dos consecuencias:

1. Leerlo es barato a partir de la segunda vez. Aun así, guárdalo en una variable: el código queda más claro.
2. Es mutable y compartido. Si modificas ese diccionario, la siguiente lectura de `ctl.statistics` verá tu cambio, no el valor de clasp:

```python
s = ctl.statistics
s["summary"]["call"] = 99
ctl.statistics["summary"]["call"]   # 99
```

Un diccionario guardado de una llamada anterior **no se actualiza**: tras el siguiente `solve`, `ctl.statistics` es un objeto nuevo y el viejo conserva los valores antiguos. Eso es justo lo que quieres para comparar llamadas.

## Tus propias estadísticas

`solve` acepta un callback `on_statistics(step, accu)`. clingo lo llama una vez por `solve`, **al terminar la búsqueda** (después de todos los `on_model`) y antes de que `solve` retorne. Recibe dos objetos editables:

- `step`: lo que acabe aquí aparece en `statistics["user_step"]`.
- `accu`: aparece en `statistics["user_accu"]`. La idea es que lo acumules entre llamadas.

A diferencia de `ctl.statistics`, estos objetos **no** son diccionarios de Python: son `StatisticsMap` y `StatisticsArray`, vistas que escriben directamente en el árbol de clasp. Implementan las interfaces de mapa y secuencia mutables de Python (`keys`, `items`, `in`, `len`, `append`, `extend`...), con reglas propias al asignar:

```python
def on_statistics(step, accu):
    step["models"] = 4                          # un valor: se guarda como 4.0
    step["nested"] = {"a": 1, "b": [1, 2, 3]}   # mapas y listas anidados
    accu["calls"] = lambda old: (old or 0) + 1  # actualización en función del valor previo
    accu["history"].append(4)                   # si ya existe como array
```

| asignas | qué ocurre |
|---|---|
| un número | se guarda como `float` |
| un `dict` | se crea un `StatisticsMap`, o se **fusiona** con el que había |
| una lista | se crea un `StatisticsArray`, o se actualiza **elemento a elemento** |
| un callable | se llama con el valor anterior (`None` si no existía) y se guarda lo que devuelve |
| una cadena | `TypeError: unexpected string` |
| un `dict` sobre una clave que es un número | `TypeError` |

Ten cuidado con las dos filas centrales: asignar no sustituye. Si `step["arr"]` vale `[10, 200, 3, 4]` y haces `step["arr"] = [9]`, el resultado es `[9, 200, 3, 4]`, no `[9]`. Y un mapa asignado sobre otro conserva las claves antiguas que no aparezcan en el nuevo.

### El `step` no empieza vacío

Lo más sorprendente: `step` **conserva lo que dejaste en la llamada anterior**. En la segunda llamada a `on_statistics`, `step.keys()` ya contiene las claves de la primera. Si una ronda no escribe una clave, `user_step` mostrará el valor de una ronda pasada. Escribe siempre todas las claves de `step` en cada llamada, incluso cuando el valor sea cero.

El acumulado, por su parte, **no se acumula solo**: `accu["x"] = 5` sobrescribe. Acumular es cosa tuya, y la forma idiomática es el callable, que recibe el valor anterior sin que tengas que leerlo antes.

## Errores frecuentes

| síntoma | causa |
|---|---|
| `if stats["summary"]["exhausted"] is True` nunca se cumple | es `1.0`, no `True` |
| `RuntimeError: statistics not (yet) available` | leíste las estadísticas dentro de `on_model` |
| tests que fallan de vez en cuando | comparas tiempos, conflictos o decisiones |
| no aparece `accu` | falta `--stats` (nivel 1) |
| `KeyError: 'solver'` | `solving.solver` (por hilo) solo existe con `--stats=2` |
| un valor de `user_step` que no corresponde a la última llamada | `step` conserva las claves de llamadas anteriores |
| un array de usuario “no se vacía” | asignar una lista actualiza elemento a elemento, no sustituye |
| un valor de `ctl.statistics` cambió solo | modificaste la instantánea cacheada en otra parte del código |

## Para seguir

- Referencia de `clingo.statistics`: <https://potassco.org/clingo/python-api/5.8/clingo/statistics.html>
- Referencia de `Control.solve` y `on_statistics`: <https://potassco.org/clingo/python-api/5.8/clingo/control.html>
- Experimento: resuelve el mismo problema difícil (por ejemplo, el palomar con 9 palomas y 8 huecos) con `--heuristic=berkmin` y con `--heuristic=vsids`, y compara `solving.solvers.conflicts`. Hazlo varias veces: verás cuánto varía con un solo hilo y cuánto con cuatro.
