# Pistas

## General

- `ctl.statistics` es un `dict` normal con valores `float`. Léelo una vez después de `solve` y guárdalo en una variable.
- Dentro de `on_model` no hay estadísticas disponibles.

## 1. Aplanar el árbol

- Recursión con tres casos: `dict` (recorre `items()`), `list` (recorre `enumerate`) y valor (una entrada con la ruta acumulada).
- Si el contenedor está vacío, el bucle no hace nada y no se añade ninguna entrada, que es lo que piden los tests.

## 2. Un informe legible

- `summary.result`: `0.0` es UNKNOWN, `1.0` SAT y `2.0` UNSAT. Un diccionario `{0: ..., 1: ..., 2: ...}` indexado con `int(valor)` basta.
- `bool(1.0)` es `True` y `bool(0.0)` es `False`.
- Los tests exigen `type(x) is int`, así que convierte cada contador con `int(...)`.

## 3. Niveles de detalle

- La hoja de configuración es `ctl.configuration.stats`, y su valor es una cadena: `str(level)`.
- El número de hilos sí debe ir en el constructor (`--parallel-mode=N`): recuerda la trampa del array `solver` del ejercicio anterior.

## 4. Estadísticas de usuario

- Las suposiciones se pasan a `solve` como `assumptions=[(symbol, True), ...]`. Convierte cada cadena con `clingo.parse_term`.
- Cuenta los modelos en una variable que `on_model` incremente y que `on_statistics` lea. clingo llama a `on_statistics` después de todos los `on_model` de esa llamada.
- Para acumular, asigna un callable: `accu["models"] = lambda old: (old or 0) + n`. La primera vez `old` es `None`.
- Para el array: la primera vez asigna una lista de un elemento; las siguientes, usa `accu["per_call"].append(n)`. Asignar una lista nueva **no** sustituye la anterior.
- Escribe `step["models"]` en todas las rondas, también cuando valga 0: `step` conserva los valores de rondas anteriores.
