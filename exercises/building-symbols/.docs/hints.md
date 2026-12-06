# Pistas

## General

- `Function` necesita una lista de `Symbol`, nunca valores de Python sueltos.
- Una vez construido un símbolo, `str(symbol)` es su forma en ASP con todo bien escapado.

## 1. De Python a símbolo

- Comprueba `isinstance(value, bool)` **antes** que `isinstance(value, int)`.
- Comprueba `Term` antes que `tuple`: una `NamedTuple` también es una `tuple`.
- `math.isinf(value)` distingue los infinitos de los demás `float`.
- `Number` ya lanza `OverflowError` por su cuenta.

## 2. Nombres válidos

- `re.fullmatch` evita que una coincidencia parcial dé el nombre por bueno.
- La expresión de la introducción no excluye `not`: compruébalo aparte.
- `Function(name, args, positive)`: el tercer parámetro es `positive`, el contrario de `negative`.

## 3. Hechos a prueba de comillas

- No escribas comillas a mano. `checked_function(predicate, row)` ya produce el término completo.
- `"\n".join(...)` no añade un salto al final, y con una lista vacía devuelve `""`.

## 4. Extremos como los calcula clingo

- `min` y `max` de Python funcionan sobre símbolos porque `Symbol` implementa la comparación.
- Convierte el iterable a lista primero: necesitas saber si está vacío y recorrerlo dos veces.
- El mínimo de un conjunto vacío es el símbolo más grande que existe, y viceversa.
