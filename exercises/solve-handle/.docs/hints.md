# Pistas

## General

- Siempre `with ctl.solve(...) as handle:`. Un handle abierto bloquea el Control.
- Convierte cada modelo en una lista de cadenas antes de guardarlo o cederlo.

## 1. Los primeros n

- `for model in handle:` pide modelos de uno en uno. Un `break` en cuanto tengas `n` deja la búsqueda pausada, y el `with` la cancela al salir.
- Comprueba `n <= 0` antes de crear nada.

## 2. Busca hasta encontrar

- Si `on_model` devuelve `False`, clingo deja de buscar.
- Guarda el modelo encontrado en una lista o variable externa al callback.
- `ctl.solve(...)` devuelve el `SolveResult`; su atributo `exhausted` es el segundo elemento de la tupla.

## 3. Con límite de tiempo

- `handle.wait(seconds)` devuelve `False` si se agotó el tiempo.
- Después de `cancel()`, `get()` devuelve un resultado con `unknown` a `True`.
- `result.satisfiable` y `result.unsatisfiable` son `False` las dos cuando el resultado es desconocido.

## 4. Un generador perezoso

- Pon el `with ctl.solve(yield_=True) as handle:` **dentro** del generador y haz `yield` dentro del `for`.
- Cuando se llama a `gen.close()`, Python lanza `GeneratorExit` en el `yield`, y el `with` hace la limpieza.

## 5. Interrupción desde otro hilo

- `threading.Timer(seconds, ctl.interrupt)` y luego `.start()`.
- Un `try`/`finally` alrededor de `ctl.solve()` garantiza que `timer.cancel()` se ejecute pase lo que pase.
- Una interrupción que llega sin búsqueda en marcha se queda pendiente para la siguiente: por eso hay que cancelar el temporizador.
