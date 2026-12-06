# Pistas

## General

- Antes de leer un atributo, comprueba `symbol.type`. Pedir `name` a un número lanza `RuntimeError: unexpected`.
- `SymbolType` se compara con `==`: `symbol.type == SymbolType.Number`.

## 1. Clasificar

- Cuatro de los siete casos salen directamente de `symbol.type`.
- Los otros tres son todos `SymbolType.Function`. Distínguelos con `symbol.name == ""` (tupla) y `len(symbol.arguments) == 0` (constante), en ese orden: `()` tiene nombre vacío *y* ningún argumento, y es una tupla.

## 2. Convertir a Python

- Escribe la función de forma recursiva sobre `symbol.arguments`. Reutilizar `kind` simplifica mucho.
- `symbol.string` da el contenido; `str(symbol)` da la forma con comillas. Aquí quieres el primero.
- Para el signo usa `symbol.negative`, no `symbol.positive`, porque así se llama el campo de `Term`.

## 3. Ordenar como clingo

- `Symbol` ya implementa `<`, así que `sorted` funciona sobre una lista de símbolos sin `key`.
- Ordena los símbolos, no las cadenas, y convierte a `str` al final.

## 4. Quitar repetidos

- Los símbolos son *hashables*: un `set` de `Symbol` detecta duplicados aunque el texto de entrada sea distinto.
- Guarda en el conjunto el símbolo, no la cadena original.
