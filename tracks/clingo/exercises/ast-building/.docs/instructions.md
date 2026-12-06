# Instrucciones

Vas a escribir un pequeño kit para generar programas sin pasar por texto. Todas las funciones usan la ubicación `LOC` que ya está definida en la plantilla, salvo `relocate`, que sirve precisamente para cambiarla.

## 1. Términos

Implementa `term(value)`, que convierte un valor de Python en un nodo término:

| `value` | resultado |
|---|---|
| `int` | `SymbolicTerm` con `clingo.Number` |
| `str` que empieza por mayúscula o por `_` | `Variable` |
| cualquier otro `str` no vacío | `SymbolicTerm` con la constante `clingo.Function(value)` |
| `clingo.Symbol` | `SymbolicTerm` con ese símbolo |

Cualquier otra cosa, incluidos `True`, `False`, los `float` y la cadena vacía, lanza `TypeError`.

```python
>>> str(term(42)), str(term("X")), str(term("red"))
('42', 'X', 'red')
>>> str(term(clingo.String('di "hola"')))
'"di \\"hola\\""'
```

## 2. Literales y reglas

Implementa `literal(name, args=(), sign="")` y `rule(head, body=())`.

- `literal` devuelve un `Literal` sobre el átomo `name(args...)`, con los argumentos convertidos por `term`. `sign` es `""`, `"not"` o `"not not"`. Cualquier otro valor lanza `ValueError`.
- `rule` devuelve un `Rule`. Si `head` es `None`, la regla es una restricción con cabeza `#false`.
- Una regla construida debe ser **igual** (`==`) a la misma regla analizada desde texto cuando solo intervienen variables.

```python
>>> str(literal("q", ["X"], "not"))
'not q(X)'
>>> str(rule(None, [literal("p", ["X"]), literal("q", ["X"], "not")]))
'#false :- p(X); not q(X).'
```

## 3. Elecciones

Implementa `choice(name, options, lower=None, upper=None, body=())`.

- Devuelve la regla `lower <= { name(o1); name(o2); ... } <= upper :- body.`
- Cada opción se convierte con `term`. Una cota `None` no aparece.

```python
>>> str(choice("pick", ["a", "b", "c"], 1, 2))
'1 <= { pick(a); pick(b); pick(c) } <= 2.'
>>> str(choice("x", [1], upper=0, body=[literal("off")]))
'{ x(1) } <= 0 :- off.'
```

## 4. Reubicar

Implementa `relocate(node, filename, line)`.

- Devuelve una **copia** de `node` en la que la ubicación de todos los nodos que la tienen empieza y acaba en `filename:line:1`.
- El nodo original no cambia.
- Debe funcionar con nodos construidos y con nodos analizados (agregados incluidos).

## 5. Resolver

Implementa `solve_statements(statements)`.

- Crea un `Control(["0"])` con un `logger` que guarde los mensajes, añade todas las sentencias con `ProgramBuilder`, haz el grounding y resuelve.
- Devuelve `(answer_sets, mensajes)`, con los answer sets en el formato de siempre: símbolos visibles como cadenas, ordenados en los dos niveles.
- Si el grounding falla, devuelve `(None, mensajes)` en vez de propagar la excepción. Los mensajes deben conservar la ubicación de las reglas.
