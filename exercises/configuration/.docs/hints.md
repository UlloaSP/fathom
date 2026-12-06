# Pistas

## General

- Las hojas no son objetos: `getattr(nodo, clave)` devuelve directamente un `str` o `None`. Los mapas y los arrays devuelven `Configuration`.
- `keys` e `is_array` son propiedades, no métodos.

## 1. Aplanar el árbol

- Escribe una función recursiva `walk(nodo, prefijo)`.
- Recorre `nodo.keys`. Para cada clave: si el valor es `str` o `None`, es una hoja; si es un array, baja a `valor[i]` para `i` en `range(len(valor))`; si no, es un mapa y bajas a él.
- No uses `conf.solver.heuristic`: sin índice equivale al hilo 0, y el test espera ver los índices.

## 2. Documentación por ruta

- Separa la ruta en `*padres, hoja = path.split(".")`.
- La descripción se pide **al padre**: `padre.description(hoja)`.
- Valida cada segmento antes de bajar: si es un número, el nodo tiene que ser un array y el índice tiene que caber; si no, la clave tiene que estar en `nodo.keys`.
- Si al bajar por un segmento intermedio obtienes una cadena, la ruta sigue más allá de una hoja: `KeyError`.

## 3. Asignar opciones

- Reutiliza la resolución de rutas de la tarea 2.
- `setattr(padre, hoja, valor_como_cadena)`.
- clingo lanza `RuntimeError("could not set option value")`. Captúralo y relánzalo como `ValueError` con la ruta, encadenando con `raise ... from exc`.
- Comprueba `bool` **antes** que `int`: en Python, `True` también es un `int`.

## 4. Consecuencias

- Necesitas `solve.models = "0"` y `solve.enum_mode = mode`.
- Cada llamada a `on_model` trae una aproximación mejor. Quédate con la **última**, convertida a cadenas dentro del callback.
- El `SolveResult` te dice si el programa era insatisfacible.

## 5. Una heurística por hilo

- El tamaño del array `solver` se decide en el constructor: `Control([f"--parallel-mode={n}"])`.
- `ctl.configuration.solver[i].heuristic = ...` para cada hilo. Recuerda que `ctl.configuration.solver.heuristic` solo toca el hilo 0.
