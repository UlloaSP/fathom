# Anatomía de un modelo

En `hello-control` usaste el `Model` para una sola cosa: sacar sus símbolos visibles. Pero el objeto que recibe `on_model` es bastante más rico. Puede decirte qué es falso además de qué es verdadero, responder preguntas sobre átomos y literales concretos, contarte qué hilo lo encontró y, según el modo de enumeración, ni siquiera representar un answer set, sino una aproximación a la intersección o a la unión de todos ellos.

Este ejercicio recorre el objeto entero. La meta es que, al ver un `Model`, sepas exactamente qué preguntas puede responder y cuánto cuesta cada una.

## Qué es un Model, físicamente

Cuando clasp encuentra un modelo estable, tiene en memoria una **asignación**: un valor de verdad para cada literal del programa ground. Además, gringo dejó al solver una **tabla de salida** que dice qué símbolos hay que imprimir y bajo qué condición. Un `clingo.Model` es una vista sobre esas dos estructuras en ese instante:

```text
           programa ground (gringo)                    clasp
 ┌────────────────────────────────────┐      ┌──────────────────────┐
 │ átomos:  p(1)=1  q(1)=4  q(2)=5 …  │      │ asignación actual    │
 │ tabla de salida:                   │ ───▶ │ 4=verdadero 5=falso …│
 │   q(1) si 4      t(1) si 4         │      └──────────┬───────────┘
 │   q(2) si 5      t(2) si 5         │                 │
 └────────────────────────────────────┘                 ▼
                                                  clingo.Model
                                     (vista; caduca al volver de on_model)
```

Los números son **literales de programa**: enteros positivos que gringo asigna a cada átomo ground. Un literal negativo es la negación del átomo. Los hechos también reciben su literal, que es verdadero en todos los modelos. La numeración concreta es un detalle interno que cambia de un programa a otro: en `{a}. {b}.` el átomo `b` puede recibir el `1`, y en `f. {a}.` lo recibe el hecho `f`. Nunca escribas un literal a mano: obtenlo siempre de la tabla de átomos.

Que el `Model` sea una vista explica sus dos propiedades más importantes: consultarlo es barato, porque no copia nada hasta que lo pides, y deja de ser válido en cuanto clasp sigue buscando.

## `symbols` a fondo

La firma completa es:

```python
model.symbols(atoms=False, terms=False, shown=False, theory=False, complement=False)
```

Los indicadores se combinan como una unión: cada uno añade un grupo de símbolos a la lista. Con este programa:

```asp
p(1..2).
{ q(X) } :- p(X).
r :- q(1), q(2).
#show q/1.
#show t(X) : q(X).
```

y el modelo en el que se eligió solo `q(1)`:

| llamada | resultado | qué es |
|---|---|---|
| `atoms=True` | `p(1) p(2) q(1)` | átomos verdaderos, con o sin `#show` |
| `terms=True` | `t(1)` | términos de `#show t : cuerpo.` cuyo cuerpo se cumple |
| `shown=True` | `q(1) t(1)` | lo que imprime clingo: átomos visibles y términos |
| `atoms=True, complement=True` | `q(2) r` | átomos **falsos** |
| `terms=True, complement=True` | `t(2)` | términos cuyo cuerpo **no** se cumple |
| `shown=True, complement=True` | `q(2) t(2)` | lo visible que es falso |

### Qué significa exactamente `complement`

`complement=True` no invierte el universo de Herbrand entero, que sería infinito. Invierte la selección **dentro de los átomos que existen tras el grounding**. Eso tiene dos consecuencias que sorprenden la primera vez:

1. **Los hechos nunca aparecen como falsos**, porque no pueden serlo.
2. **Los átomos que gringo eliminó no aparecen en ningún lado.** En `{a}. c :- b.`, el átomo `b` no está en la cabeza de ninguna regla, así que gringo descarta también la regla de `c`. Ni `b` ni `c` llegan al solver, y por tanto ninguno sale como falso.

```python
>>> # modelo vacío de "{a}. c :- b."
>>> model.symbols(atoms=True, complement=True)
[a]                        # ni b ni c: no existen para el solver
```

Si necesitas saber si un átomo cualquiera es falso, no busques en el complemento: pregunta por él directamente con `contains`.

### `theory`

`theory=True` añade los átomos de teoría (`&diff{…}`, `&sum{…}`) que son verdaderos. No los verás hasta el nivel 9; mientras tanto devuelve una lista vacía.

## Dos maneras de preguntar por un átomo

### `contains(symbol)`: por nombre

```python
model.contains(clingo.Function("q", [clingo.Number(1)]))   # True o False
```

`contains` busca el símbolo en la tabla de átomos y mira su valor. Tiene tres matices:

- Recibe un `Symbol`, no una cadena. Si le pasas `"q(1)"`, el error es un críptico `AttributeError` sobre `_rep`. Para pasar de texto a símbolo, `clingo.parse_term("q(1)")`.
- Un átomo que no existe tras el grounding da `False`, no un error. Es la respuesta correcta: lo que no existe no puede ser verdadero.
- **Solo mira átomos.** Un término de `#show t(1) : q(1).` puede aparecer en `symbols(shown=True)` y, aun así, `contains(t(1))` devuelve `False`. `t(1)` no es un átomo del programa: es una etiqueta de salida.

### `is_true(literal)`: por literal

```python
lit = model.context.symbolic_atoms[clingo.Function("q", [clingo.Number(1)])].literal
model.is_true(lit)     # ¿es verdadero q(1)?
model.is_true(-lit)    # ¿es verdadero not q(1)?
```

`is_true` trabaja con literales de programa, que es el idioma interno de clingo. Lo usarás mucho cuando escribas propagadores y observadores, porque ahí solo tendrás números. Ventajas frente a `contains`:

- Acepta **literales negativos**, así que pregunta por `not q(1)` sin rodeos.
- Si ya tienes el literal guardado, evita la búsqueda por símbolo.

Para obtener el literal necesitas la tabla de átomos simbólicos. Dentro del callback está en `model.context.symbolic_atoms`; fuera, en `ctl.symbolic_atoms`. `symbolic_atoms[símbolo]` devuelve `None` si el átomo no existe, y en ese caso no hay literal que consultar: el átomo es falso y su negación, verdadera. El ejercicio `symbolic-atoms` del nivel 5 explora esa tabla en detalle.

| | `contains` | `is_true` |
|---|---|---|
| entrada | `Symbol` | entero (literal de programa) |
| negación | no | sí, con `-lit` |
| átomo inexistente | `False` | tienes que comprobar el `None` antes |
| términos de `#show` | `False` | no aplica |

## Metadatos del modelo

| atributo | tipo | qué dice |
|---|---|---|
| `number` | `int` | posición del modelo en la enumeración, empezando en 1 |
| `thread_id` | `int` | hilo de clasp que lo encontró |
| `type` | `ModelType` | modelo estable, o aproximación de consecuencias |
| `cost` | `list[int]` | coste por nivel de prioridad; `[]` sin optimización |
| `priority` | `list[int]` | los niveles de prioridad de `cost`, en el mismo orden |
| `optimality_proven` | `bool` | si ya se ha demostrado que el coste es óptimo |
| `context` | `SolveControl` | acceso al solver durante la búsqueda |

### `number` y `thread_id` con varios hilos

Con `--parallel-mode=N` clasp lanza N hilos que compiten por encontrar modelos. Cada modelo indica quién lo encontró en `thread_id` (de `0` a `N-1`), pero `number` sigue siendo **global y consecutivo**: clingo serializa las llamadas a `on_model`, así que nunca recibirás dos modelos a la vez ni verás huecos en la numeración. Ojo, serializar no es lo mismo que usar un solo hilo: con cuatro hilos de clasp, `on_model` se ejecuta desde cuatro hilos del sistema distintos, uno detrás de otro. Puedes acumular resultados en una lista sin cerrojos, pero no cuentes con variables locales al hilo (`threading.local`) ni con estar en el hilo principal.

Qué hilo encuentra cada modelo depende del reparto de trabajo y no es reproducible. Nunca lo uses en un test más allá de comprobar el rango.

### `cost`, `priority` y `optimality_proven`

Sin `#minimize`, `#maximize` ni restricciones débiles, `cost` y `priority` son listas vacías y `optimality_proven` es `False`. Con optimización:

```asp
{ a; b; c }.
:- not a, not b.
#minimize { 1@2 : a; 1@2 : b }.
#minimize { 3@1 : c; 1@1 : a }.
```

el primer modelo puede llegar con `cost = [1, 0]` y `priority = [2, 1]`: coste 1 en la prioridad 2 y coste 0 en la prioridad 1, de mayor a menor importancia. El ejercicio `optimization` está dedicado a esto.

### `extend`: una trampa

```python
model.extend([clingo.Function("extra")])
```

Parece que añade símbolos al modelo, pero no lo hace: `symbols()` sigue devolviendo lo mismo. Lo que hace es pedir a la **aplicación** de clingo que imprima esos símbolos junto al modelo. Solo tiene efecto cuando tu código corre dentro de un `clingo.Application` (nivel 11). Desde un `Control` normal es una operación vacía y no da ningún error.

## Cuando el modelo no es un answer set

`--enum-mode` cambia lo que clasp enumera:

| modo | `model.type` | qué es cada modelo |
|---|---|---|
| `auto`, `bt`, `record` | `StableModel` | un answer set |
| `brave` | `BraveConsequences` | aproximación a la **unión** de todos los answer sets |
| `cautious` | `CautiousConsequences` | aproximación a la **intersección** |

En modo `brave`, clasp encuentra un answer set, lo reporta, y luego busca otro que contenga algún átomo que aún no haya aparecido. Cada modelo reportado es la unión acumulada hasta ese momento, así que crece. En `cautious` ocurre lo contrario: cada modelo es la intersección acumulada, que se va encogiendo. **Solo el último es la respuesta.** Por ejemplo, para:

```asp
1 { a; b; c } 2.
:- a, c.
d :- a.
d :- b.
```

```text
brave     modelo 1: b d
          modelo 2: b c d
          modelo 3: a b c d      ← la unión: es la respuesta
```

Para quedarte con el último sin guardar todos, `solve` acepta `on_last`, que se llama una sola vez con el modelo final. Como siempre, extrae lo que necesites dentro del callback. Si el programa es insatisfacible, `on_last` no se llama.

Mientras la enumeración no ha terminado, `model.is_consequence(literal)` responde `True`, `False` o `None`. El `None` significa “todavía no se sabe”: en modo `brave`, un átomo que no ha aparecido en ningún answer set todavía podría aparecer en el siguiente.

## Errores frecuentes

| síntoma | causa |
|---|---|
| `contains` devuelve `False` para algo que se imprime | es un término de `#show`, no un átomo |
| `contains` lanza `AttributeError: 'str' object has no attribute '_rep'` | le pasaste una cadena; usa `parse_term` |
| `symbolic_atoms[s].literal` lanza `AttributeError` | el átomo no existe y la búsqueda devolvió `None` |
| un átomo “falso” no sale en el complemento | gringo lo eliminó, o es un hecho |
| las consecuencias salen incompletas | te quedaste con el primer modelo y no con el último |
| `extend` no cambia nada | solo funciona dentro de una `Application` |
| `cost` siempre `[]` | el programa no tiene sentencias de optimización |

## Para seguir

- Referencia de `clingo.solving.Model` y `ModelType`: <https://potassco.org/clingo/python-api/5.8/clingo/solving.html>
- Referencia de `Control.solve` y sus callbacks (`on_model`, `on_last`): <https://potassco.org/clingo/python-api/5.8/clingo/control.html>
- Experimento recomendado: ejecuta `python -m clingo 0 --enum-mode=brave` y luego `--enum-mode=cautious` sobre el programa de arriba, y compara cada `Answer:` con la lista de answer sets que da `0` sin modo especial.
