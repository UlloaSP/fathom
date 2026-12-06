# Instrucciones

Vas a escribir cuatro funciones en `symbol_anatomy.py` que abren un `clingo.Symbol` por dentro. Las dos primeras reciben símbolos; las dos últimas reciben términos escritos en sintaxis ASP, que tendrás que convertir en símbolos con `clingo.parse_term`.

## 1. Clasificar

Implementa `kind(symbol)`. Devuelve una de estas cadenas:

| resultado | cuándo |
|---|---|
| `"number"` | `42`, `-7` |
| `"string"` | `"hola"` |
| `"infimum"` | `#inf` |
| `"supremum"` | `#sup` |
| `"tuple"` | `(1,2)`, `(1,)`, `()` |
| `"constant"` | `a`, `-a` |
| `"function"` | `f(1)`, `-f(1)` |

```python
>>> kind(parse_term("(1,)"))
'tuple'
>>> kind(parse_term("(1)"))
'number'
```

## 2. Convertir a Python

Implementa `to_python(symbol)`, que convierte el símbolo recursivamente:

| símbolo | resultado |
|---|---|
| número | `int` |
| cadena | `str` con el contenido, sin comillas |
| `#inf` / `#sup` | `float("-inf")` / `float("inf")` |
| tupla | `tuple` con los elementos convertidos |
| constante o función | `Term(name, args, negative)`, con `args` como `tuple` de elementos convertidos |

La clase `Term` ya está definida en el fichero.

```python
>>> to_python(parse_term('edge(n(1),"b",(1,2))'))
Term(name='edge', args=(Term(name='n', args=(1,), negative=False), 'b', (1, 2)), negative=False)
>>> to_python(parse_term("-a"))
Term(name='a', args=(), negative=True)
```

## 3. Ordenar como clingo

Implementa `sort_like_clingo(terms)`.

- `terms` es una lista de cadenas en sintaxis ASP.
- Devuelve los mismos términos ordenados según el orden de los símbolos de clingo, cada uno escrito como lo imprime clingo (`str` del símbolo).

```python
>>> sort_like_clingo(["#sup", '"z"', "f(1)", "a", "10", "#inf"])
['#inf', '10', 'a', '"z"', 'f(1)', '#sup']
>>> sort_like_clingo(["f(2-1)", "(3)"])
['3', 'f(1)']
```

## 4. Quitar repetidos

Implementa `unique(terms)`.

- Elimina los términos que denotan **el mismo símbolo** que alguno anterior, aunque estén escritos de otra forma.
- Conserva el orden de la primera aparición de cada símbolo.
- Devuelve cada término como lo imprime clingo.

```python
>>> unique(["f(2)", "f(1+1)", "f(4/2)", "(2)", "2"])
['f(2)', '2']
>>> unique(["a", '"a"', "-a", "(a,)"])
['a', '"a"', '-a', '(a,)']
```
