# El veredicto del solver

En `hello-control` usaste `solve` para recoger modelos y descartaste lo que devolvía. Ese valor de retorno, un `clingo.SolveResult`, es el veredicto de la búsqueda: dice si el programa tiene modelos, si clasp llegó a explorar todo el espacio y si alguien cortó la búsqueda antes de tiempo. Leerlo mal produce conclusiones falsas del tipo “este programa tiene exactamente tres modelos” cuando solo sabes que tiene *al menos* tres.

Este ejercicio desmonta el `SolveResult`, explica cómo se relaciona con el número de modelos que pides y enseña los tres callbacks que acompañan a `on_model`.

## Cuatro bits, no un estado

El terminal de clingo resume cada búsqueda en una palabra: `SATISFIABLE`, `UNSATISFIABLE` o `UNKNOWN`. Por dentro, el resultado no es una enumeración de tres valores sino un pequeño campo de bits. Su `repr` lo delata:

```python
>>> result = ctl.solve()
>>> result
SolveResult(5)
>>> str(result)
'SAT'
```

Ese `5` es la suma de los indicadores que libclingo devuelve:

| bit | valor | propiedad de Python |
|---|---|---|
| satisfacible | 1 | `satisfiable` es `True` |
| insatisfacible | 2 | `unsatisfiable` es `True` |
| agotado | 4 | `exhausted` |
| interrumpido | 8 | `interrupted` |

Las combinaciones que verás en la práctica:

| `repr` | `str` | qué significa |
|---|---|---|
| `SolveResult(5)` | `SAT` | hay modelos y clasp exploró todo el espacio |
| `SolveResult(1)` | `SAT` | hay modelos, pero la búsqueda paró antes de acabar (límite de modelos u `on_model` devolvió `False`) |
| `SolveResult(6)` | `UNSAT` | no hay modelos; un UNSAT siempre agota la búsqueda |
| `SolveResult(9)` | `SAT` | hay modelos y alguien llamó a `interrupt` después del primero |
| `SolveResult(8)` | `UNKNOWN` | interrumpido antes de encontrar ningún modelo o de demostrar que no los hay |

Fíjate en que `SAT` cubre tres situaciones muy distintas. Si tu programa necesita saber si la enumeración fue completa, `str(result)` no basta: tienes que mirar `exhausted`.

## `satisfiable` tiene tres valores

`satisfiable` y `unsatisfiable` no son simples booleanos. Cuando el resultado es `UNKNOWN`, ambos valen `None`:

| resultado | `satisfiable` | `unsatisfiable` | `unknown` |
|---|---|---|---|
| SAT | `True` | `False` | `False` |
| UNSAT | `False` | `True` | `False` |
| UNKNOWN | `None` | `None` | `True` |

`None` es la forma honesta de decir “no lo sé”. Por eso `if not result.satisfiable:` es un error sutil: trata un UNKNOWN como si fuera un UNSAT. Compara con `is True`, `is False` o consulta `unknown` primero.

## El objeto en sí siempre es verdadero

`SolveResult` no define `__bool__` ni `__eq__`. Las consecuencias son dos trampas que conviene ver una vez:

```python
>>> r = ctl.solve()          # un programa insatisfacible
>>> str(r)
'UNSAT'
>>> bool(r)
True                         # cualquier objeto sin __bool__ es verdadero
>>> r == "UNSAT"
False                        # compara identidad, no contenido
>>> str(r) == "UNSAT"
True
```

`if ctl.solve():` entra siempre en la rama verdadera, también cuando no hay modelos. Usa las propiedades.

## Cómo termina una búsqueda

Una llamada a `solve` puede acabar de cuatro maneras. Cada una deja una huella distinta en el resultado:

```text
                         ┌────────────────────────────────────────┐
                         │  clasp busca el siguiente modelo        │
                         └────────────────────────────────────────┘
          │                    │                    │                    │
   no quedan modelos     se alcanza el        on_model devuelve     alguien llama a
   (espacio agotado)     límite --models      un valor falso         Control.interrupt
          │                    │                    │                    │
   exhausted=True        exhausted=False      exhausted=False       interrupted=True
   interrupted=False     interrupted=False    interrupted=False     exhausted=False
```

Los casos centrales en detalle:

### Agotar el espacio

Con `Control(["0"])`, clasp enumera hasta que demuestra que no queda ningún modelo nuevo. El resultado es `SAT` agotado si encontró alguno y `UNSAT` si no. Es el único caso en el que el número de modelos que has contado es el número real de answer sets.

### Llegar al límite

`--models=N` pide como mucho `N` modelos. Aquí aparece la trampa central del ejercicio. Si el programa tiene exactamente `N` modelos, clasp se detiene al encontrar el `N`-ésimo y **no comprueba** si quedaba alguno más:

```python
>>> ctl = clingo.Control(["--models=4"])
>>> ctl.add("{a; b}.")       # exactamente 4 modelos
>>> ctl.ground()
>>> r = ctl.solve()
>>> r.exhausted
False
```

Con `--models=5` sobre el mismo programa, clasp busca un quinto modelo, no lo encuentra y el resultado sí está agotado. La moraleja: para saber si un programa tiene **más de** `N` modelos, pide `N + 1`.

Algunas formas equivalentes de escribir el número de modelos, todas aceptadas por el constructor:

```python
clingo.Control(["0"])
clingo.Control(["--models=0"])
clingo.Control(["-n", "0"])
clingo.Control(["-n0"])
```

Un valor que no es un número no espera a `solve`: el constructor lanza `RuntimeError` con un mensaje como `'abc' invalid value for: 'models'`.

### Parar desde `on_model`

`on_model` puede devolver un valor para decidir si la búsqueda continúa. La regla exacta, comprobada en clingo 5.8, es:

| valor devuelto | efecto |
|---|---|
| `None` (no devolver nada) | continúa |
| `True` | continúa |
| `False`, `0`, `""` o cualquier otro valor falso | se detiene tras este modelo |

Es decir: `None` es especial. Una lambda como `lambda m: lista.append(...)` devuelve `None` y no corta nada, pero `lambda m: contador.update(...) or 0` sí lo haría. Parar desde `on_model` produce el mismo resultado que el límite de modelos: `SAT`, no agotado, no interrumpido.

### Interrumpir

`Control.interrupt()` pide a clasp que abandone la búsqueda en cuanto pueda. Es seguro llamarlo desde otro hilo, que es su uso natural: un temporizador que corta una búsqueda demasiado larga.

```python
import threading

timer = threading.Timer(2.0, ctl.interrupt)
timer.start()
result = ctl.solve()
timer.cancel()
```

Si la búsqueda se interrumpe antes de encontrar un modelo o de demostrar que no existe, el resultado es `UNKNOWN`. Si ya había encontrado alguno, es `SAT` con `interrupted=True`.

Un detalle poco documentado: **la interrupción queda pendiente**. Si llamas a `interrupt()` cuando no hay ninguna búsqueda en marcha, la siguiente llamada a `solve` termina de inmediato con `UNKNOWN` y cero modelos. La llamada posterior vuelve a funcionar con normalidad. Es útil para tests (es la forma más fiable de fabricar un `UNKNOWN`) y peligroso en código real si una interrupción vieja se queda colgada.

Otro detalle: el constructor no acepta `--time-limit`. Esa opción pertenece a la aplicación de línea de comandos, no a libclingo, y `Control(["--time-limit=1"])` falla con `unknown option`. Desde Python, los límites de tiempo se implementan con `interrupt`.

## Qué significa UNKNOWN de verdad

`UNKNOWN` no es un tercer valor de verdad del programa. El programa tiene o no tiene answer sets; `UNKNOWN` solo dice que esta búsqueda no llegó a averiguarlo. En la práctica sale de una interrupción, ya sea tuya o de una herramienta que envuelve a clingo con un límite de tiempo.

Si recibes un `UNKNOWN`, no puedes concluir nada sobre el programa. Si recibes un `SAT` no agotado, sabes que hay *al menos* tantos modelos como has visto. Solo un resultado agotado te da la cifra exacta.

## Los otros callbacks de `solve`

`solve` acepta, además de `on_model`, varios callbacks más. Tres de ellos tienen que ver con el veredicto:

| callback | recibe | cuándo se llama |
|---|---|---|
| `on_model` | `Model` | por cada modelo encontrado |
| `on_finish` | `SolveResult` | una vez, al acabar la búsqueda |
| `on_last` | `Model` | una vez, con el último modelo, si hubo alguno |

`on_unsat`, `on_core` y `on_statistics` también existen; los verás en los niveles 3 y 6.

### El orden no es el que esperas

Lo intuitivo sería que `on_last` llegara justo después del último `on_model` y antes de `on_finish`. En clingo 5.8 ocurre al revés:

```text
{a; b}. con "0"              →  model 1, model 2, model 3, model 4, finish SAT, last 4
{a; b; c}. con --models=2    →  model 1, model 2, finish SAT, last 2
a :- not a.                  →  finish UNSAT
```

`on_last` llega **después** de `on_finish`, y en un UNSAT no llega nunca. El último modelo se guarda internamente y se entrega al cerrar la búsqueda. Como siempre, el `Model` que recibes en `on_last` solo es válido durante esa llamada.

`on_last` brilla en optimización, donde el último modelo es el mejor encontrado. Lo verás en `optimization`.

### Excepciones dentro de los callbacks

Aquí los callbacks no se comportan igual:

- Una excepción lanzada en `on_model` interrumpe la búsqueda y se propaga desde `solve` como cualquier excepción de Python. Puedes capturarla.
- Una excepción lanzada en `on_finish` **termina el proceso**. clingo imprime `error in SolveEventHandler::on_finish going to terminate:` seguido del mensaje, y el intérprete sale con código 1 sin ejecutar ningún `except` ni `finally`.

Si tu `on_finish` hace algo que pueda fallar, envuélvelo tú mismo en un `try`.

## Modelos por defecto y optimización

Sin argumentos, `Control()` no equivale exactamente a `--models=1`. El valor por defecto es “automático”: un modelo para programas normales, y todos los modelos que mejoran la solución para programas con `#minimize` o `#maximize`. Con un programa de optimización:

| argumentos | llamadas a `on_model` | `exhausted` |
|---|---|---|
| ninguno | una por cada mejora, hasta demostrar el óptimo | `True` |
| `["--models=1"]` | una, la primera solución, sea buena o mala | `False` |

En el segundo caso clingo incluso avisa: `#models not 0: optimality of last model not guaranteed.` El nivel 3 entra en detalle. Por ahora basta con no sorprenderse si un `Control()` sin argumentos llama varias veces a `on_model`.

## Resolver dos veces el mismo programa

Un `Control` se puede resolver más de una vez. Sin cambios en el programa, la segunda llamada vuelve a enumerar los mismos modelos desde el principio: el límite `--models` se aplica a cada llamada, no al total. Es la puerta de entrada al multi-shot del nivel 4.

## Errores frecuentes

| síntoma | causa |
|---|---|
| `if ctl.solve():` siempre entra | `SolveResult` no define `__bool__`; usa `satisfiable` |
| `result == "SAT"` siempre es `False` | no hay `__eq__`; compara `str(result)` o las propiedades |
| un UNKNOWN se trata como UNSAT | `not result.satisfiable` es verdadero también con `None` |
| “tiene exactamente N modelos” pero hay más | contaste con `--models=N` y `exhausted` era `False` |
| la búsqueda se para tras un modelo sin motivo | `on_model` devuelve un valor falso distinto de `None` |
| `solve` devuelve UNKNOWN al instante | quedó pendiente una llamada antigua a `interrupt()` |
| el proceso muere sin traza al acabar | una excepción en `on_finish` |
| `on_last` no se llama | el resultado fue UNSAT o UNKNOWN sin modelos |

## Para seguir

- Referencia de `clingo.solving` (`SolveResult`, `SolveHandle`, `Model`): <https://potassco.org/clingo/python-api/5.8/clingo/solving.html>
- Referencia de `Control.solve` y `Control.interrupt`: <https://potassco.org/clingo/python-api/5.8/clingo/control.html>
- Experimento recomendado: ejecuta un problema difícil, por ejemplo el palomar con 14 palomas y 13 huecos, e interrúmpelo con un `threading.Timer` a los 0,2 segundos. Observa el `repr` del resultado y compáralo con el de interrumpir desde `on_model`.
