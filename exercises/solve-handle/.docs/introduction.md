# El SolveHandle

Hasta ahora has resuelto siempre igual: llamas a `solve`, clingo busca hasta el final y, por el camino, te va llamando con cada modelo. Quien manda es el solver; tu código solo reacciona. Eso basta para enumerar, pero se queda corto en cuanto quieres algo más fino: los tres primeros modelos y ni uno más, un límite de tiempo, una interfaz que no se congele mientras clasp piensa, un botón de cancelar.

Para eso `solve` tiene dos interruptores, `yield_` y `async_`, y un objeto que aparece cuando los activas: el `SolveHandle`. Este ejercicio va de quién controla la búsqueda y de cómo pararla limpiamente.

## Empujar o tirar

```text
solve(on_model=f)                     solve(yield_=True)
───────────────────────────           ───────────────────────────
clasp ──modelo──▶ f(m)                tu código ──"siguiente"──▶ clasp
clasp ──modelo──▶ f(m)                tu código ◀──modelo─────── clasp
clasp ──modelo──▶ f(m)                (clasp espera, parado, hasta
      …hasta agotar                    que pidas el siguiente)
```

Con callbacks, clasp **empuja** los modelos hacia ti. Con `yield_=True` eres tú quien **tira** de ellos: el solver encuentra un modelo, se detiene y no vuelve a buscar hasta que pidas el siguiente. Ese detalle lo cambia todo: si nunca pides el siguiente, el resto de la búsqueda nunca ocurre. Un programa con 2⁴⁰ modelos se puede usar perfectamente si solo te interesan los cuatro primeros.

`async_=True` es un eje independiente: decide **en qué hilo** corre la búsqueda. Con `async_`, `solve` vuelve al instante y clasp trabaja en segundo plano mientras tu hilo hace otras cosas.

| `yield_` | `async_` | `solve` devuelve | quién avanza la búsqueda |
|---|---|---|---|
| `False` | `False` | `SolveResult` | clasp, de principio a fin, en tu hilo |
| `True` | `False` | `SolveHandle` | tú, modelo a modelo, en tu hilo |
| `False` | `True` | `SolveHandle` | clasp, de principio a fin, en otro hilo |
| `True` | `True` | `SolveHandle` | tú, modelo a modelo, en otro hilo |

## El handle por dentro

| método | qué hace |
|---|---|
| `for m in handle` | pide modelos uno tras otro hasta agotar la búsqueda |
| `wait(timeout=None)` | espera a que haya un resultado; devuelve si lo hay |
| `get()` | devuelve el `SolveResult`; bloquea si la búsqueda sigue en marcha |
| `cancel()` | detiene la búsqueda en curso |
| `resume()` | descarta el modelo actual y busca el siguiente |
| `model()` | el modelo actual, o `None` si no queda ninguno |
| `last()` | el último modelo calculado, tras terminar |
| `core()` | literales del núcleo insatisfacible (ejercicio `assumptions-and-cores`) |

### `with` no es opcional

Un `SolveHandle` abierto **bloquea el Control**. Mientras exista, cualquier operación que modifique el programa falla:

```python
handle = ctl.solve(yield_=True)
next(iter(handle))
ctl.ground([("base", [])])
# RuntimeError: Program updates not supported!
ctl.solve()
# RuntimeError: Program updates not supported!
```

El mensaje despista, porque `solve` no actualiza nada. Lo que de verdad dice es: “hay una búsqueda abierta y no puedo empezar otra ni tocar el programa”. Las estadísticas tampoco están disponibles (`RuntimeError: statistics not (yet) available`). En cambio, `ctl.add` sí funciona, porque solo guarda texto todavía sin instanciar.

El bloqueo dura hasta que el handle se cierra. Hay dos formas de cerrarlo: salir de un bloque `with`, que cancela la búsqueda si sigue viva y libera los recursos, o que el recolector de basura destruya el objeto. La segunda depende de cuándo desaparezca la última referencia, y en código real eso es imprevisible. Usa siempre:

```python
with ctl.solve(yield_=True) as handle:
    for model in handle:
        ...
# aquí el Control vuelve a estar libre
```

### Cuánto vive cada Model

En modo `yield_`, el `Model` de cada iteración es válido **hasta que pidas el siguiente**: la siguiente vuelta del `for`, un `resume()` o la salida del `with`. Es más tiempo que en un callback, pero la regla es la misma: si quieres conservar algo, cópialo antes.

Esto tiene una consecuencia directa cuando envuelves el handle en un generador de Python:

```python
def iter_models(ctl):
    with ctl.solve(yield_=True) as handle:
        for model in handle:
            yield [str(s) for s in model.symbols(shown=True)]   # bien
            # yield model                                        # mal: caduca
```

Ceder el `Model` en bruto sería entregar a quien llama un objeto que caducará en cuanto pida el siguiente elemento. Ceder una copia es seguro.

Y el `with` dentro del generador hace un trabajo importante. Si quien llama abandona el generador a medias y llama a `gen.close()`, Python lanza `GeneratorExit` en el punto del `yield`. Eso hace salir del `with`, que cancela la búsqueda y libera el Control. Sin el `with`, el handle seguiría abierto hasta que el recolector se acordara de él.

## Cuatro formas de parar

| mecanismo | cómo | `exhausted` | `interrupted` |
|---|---|---|---|
| agotar | dejar que la búsqueda termine | `True` | `False` |
| `return False` en `on_model` | el callback pide parar | `False` | `False` |
| `break` + `get()` | dejas de pedir modelos | `False` | `False` |
| `cancel()` o `interrupt()` | parada forzada | `False` | `True` |

Los tres primeros son paradas “amables”: la búsqueda no estaba en mitad de nada, simplemente no se le pide más. `interrupted` solo se activa cuando la búsqueda se corta en seco.

### `on_model` puede devolver un booleano

Si `on_model` devuelve `False`, clingo deja de buscar después de ese modelo. Devolver `None` (no poner `return`) o `True` significa seguir. Es la forma más sencilla de “buscar hasta encontrar uno que me guste”, sin handle ni hilos.

Si combinas `yield_=True` con un `on_model` que devuelve `False`, el modelo que provocó la parada todavía se entrega al `for`: el callback se ejecuta antes de que el modelo llegue a tu bucle.

### `break` sin más

Si sales del `for` con `break`, la búsqueda queda **pausada** en el último modelo. Un `get()` posterior no la reanuda: devuelve el resultado acumulado (`SAT`, con `exhausted=False`). Al salir del `with`, el handle se cancela y se cierra.

### `cancel` e `interrupt`

`handle.cancel()` detiene la búsqueda asociada a ese handle. `ctl.interrupt()` hace lo mismo sobre cualquier búsqueda en curso del Control, y está pensado para llamarse **desde otro hilo**, o desde un manejador de señales:

```python
import signal
signal.signal(signal.SIGINT, lambda *_: ctl.interrupt())
result = ctl.solve()      # Ctrl+C ahora corta la búsqueda en lugar de matar el proceso
```

`interrupt` también funciona desde dentro de `on_model`.

Una trampa: **una interrupción sin búsqueda en marcha no se pierde, se queda pendiente.** Si llamas a `ctl.interrupt()` y después a `ctl.solve()`, esa búsqueda empieza ya interrumpida y devuelve `UNKNOWN` al instante. La siguiente vuelve a ser normal. Si usas un temporizador para interrumpir, cancélalo cuando la búsqueda termine antes de tiempo, o la interrupción caerá sobre la siguiente llamada.

## Búsqueda en segundo plano

```python
with ctl.solve(async_=True) as handle:
    if not handle.wait(5.0):     # espera como mucho 5 segundos
        handle.cancel()
    result = handle.get()
```

`wait` cambia de comportamiento según el signo del tiempo:

| llamada | comportamiento |
|---|---|
| `wait()` o `wait(-1)` | bloquea hasta que haya resultado |
| `wait(5.0)` | bloquea como mucho 5 segundos |
| `wait(0)` | no bloquea: solo consulta si ya hay resultado |

Devuelve `True` si hay resultado y `False` si se agotó el tiempo. Con `yield_` además de `async_`, “resultado” significa “el siguiente modelo o el final”.

### Qué pasa con el GIL

clingo libera el GIL de Python mientras clasp busca, así que tu hilo principal sigue ejecutando código Python a plena velocidad durante una búsqueda asíncrona. Por eso una interfaz puede seguir respondiendo, o un servidor atendiendo peticiones, mientras el solver trabaja.

### En qué hilo corren los callbacks

| modo | hilo de `on_model` |
|---|---|
| bloqueante, un hilo de clasp | el tuyo |
| `yield_` | el tuyo |
| `async_` | **un hilo del solver** |
| `--parallel-mode=N` | cualquiera de los N hilos, de uno en uno |

Con `async_`, tu `on_model` se ejecuta en paralelo con tu hilo principal. Si los dos tocan la misma estructura de datos, necesitas un cerrojo o una cola.

### `async_` y `yield_` juntos

Es el modo más manual: tú decides cuándo buscar el siguiente modelo, y la búsqueda ocurre en segundo plano:

```python
with ctl.solve(async_=True, yield_=True) as handle:
    while True:
        handle.resume()          # busca el siguiente en segundo plano
        while not handle.wait(0.1):
            refrescar_interfaz()
        model = handle.model()
        if model is None:        # no quedan modelos
            break
        mostrar(model)
```

## Excepciones dentro de los callbacks

Si `on_model` lanza una excepción, clingo detiene la búsqueda y la vuelve a lanzar desde `solve`, con su tipo original. El Control queda en buen estado y puedes volver a resolver. No hace falta envolver el callback entero en `try`.

## Errores frecuentes

| síntoma | causa |
|---|---|
| `RuntimeError: Program updates not supported!` | hay un handle sin cerrar; usa `with` |
| el programa enumera para siempre aunque solo quieres unos pocos | usas callbacks en lugar de `yield_` + `break` |
| los modelos guardados en un generador salen corruptos | cediste el `Model` en lugar de una copia |
| una búsqueda devuelve `UNKNOWN` al instante | quedó una interrupción pendiente de antes |
| datos inconsistentes con `async_` | `on_model` corre en otro hilo y compartes estado sin cerrojo |
| `wait(0)` siempre `False` | estás consultando, no esperando; da un tiempo positivo |

## Para seguir

- Referencia de `SolveHandle` y `SolveResult`: <https://potassco.org/clingo/python-api/5.8/clingo/solving.html>
- Referencia de `Control.solve` y `Control.interrupt`: <https://potassco.org/clingo/python-api/5.8/clingo/control.html>
- Experimento recomendado: con el problema de las palomas de los tests, lanza una búsqueda asíncrona e imprime un punto cada décima de segundo hasta que pase un segundo. Después prueba lo mismo con un `on_model` que modifique una lista que tu bucle también lee.
