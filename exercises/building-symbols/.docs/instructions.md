# Instrucciones

Vas a escribir en `building_symbols.py` las piezas para llevar datos de Python a clingo de forma segura: convertir valores en símbolos, validar nombres, generar hechos y calcular extremos con el orden de clingo.

## 1. De Python a símbolo

Implementa `to_symbol(value)`:

| valor de Python | símbolo |
|---|---|
| `int` | `Number` |
| `str` | `String` |
| `tuple` | `Tuple_`, con los elementos convertidos recursivamente |
| `Term(name, args, negative)` | `Function`, con los argumentos convertidos |
| `math.inf` / `-math.inf` | `Supremum` / `Infimum` |

- Los `bool` deben lanzar `TypeError`, aunque Python los considere enteros.
- Cualquier otro tipo (`float` finito, `None`, listas, diccionarios…) lanza `TypeError`.
- Un entero fuera del rango de 32 bits debe lanzar `OverflowError`.

```python
>>> to_symbol((1, ("a", 2), ()))
Function('', [Number(1), Function('', [String('a'), Number(2)], True), Function('', [], True)], True)
>>> str(to_symbol(Term("f", (Term("g", (1,)),), True)))
'-f(g(1))'
```

## 2. Nombres válidos

Implementa `is_identifier(name)` y `checked_function(name, args=(), negative=False)`.

- `is_identifier` devuelve `True` si `name` puede usarse en un programa como constante o nombre de función. La gramática exacta está en la introducción, y `not` no vale.
- `checked_function` construye la función con los argumentos convertidos por `to_symbol`, o lanza `ValueError` si el nombre no es válido.
- Actualiza `to_symbol` para que los `Term` pasen por `checked_function`.

```python
>>> is_identifier("x'"), is_identifier("Hola"), is_identifier("not")
(True, False, False)
>>> checked_function("p", [1, "x", (2, 3)])
Function('p', [Number(1), String('x'), Function('', [Number(2), Number(3)], True)], True)
```

## 3. Hechos a prueba de comillas

Implementa `facts(predicate, rows)`.

- `rows` es un iterable de tuplas de valores de Python. Cada tupla es una fila.
- Devuelve un hecho por fila, terminado en punto, separados por saltos de línea y sin salto final.
- Una fila vacía produce un átomo sin argumentos. Sin filas, la cadena vacía.
- Un nombre de predicado inválido lanza `ValueError`.
- Ningún dato debe poder añadir hechos que no estaban en `rows`.

```python
>>> print(facts("edge", [(1, 2), (2, 3)]))
edge(1,2).
edge(2,3).
>>> facts("flag", [()])
'flag.'
```

## 4. Extremos como los calcula clingo

Implementa `min_max(values)`.

- Convierte los valores con `to_symbol` y devuelve la tupla `(mínimo, máximo)` como símbolos, según el orden de clingo.
- Para un iterable vacío devuelve lo mismo que `#min` y `#max` sobre un conjunto vacío.
- Acepta cualquier iterable, también generadores.

```python
>>> min_max(["z", Term("a"), 5, Term("f", (1,))])
(Number(5), Function('f', [Number(1)], True))
```
