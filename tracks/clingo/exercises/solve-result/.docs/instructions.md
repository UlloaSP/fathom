# Instrucciones

Vas a escribir cuatro funciones en `solve_result.py`. Todas reciben un programa ASP y miran la búsqueda desde fuera: cuántos modelos salieron, qué dijo el `SolveResult` y en qué orden llegaron los callbacks.

## 1. Contar modelos

Implementa `count_models(program, limit=0)`.

- Resuelve el programa pidiendo como mucho `limit` modelos. `0` significa todos.
- Devuelve cuántas veces se llamó a `on_model`.

```python
>>> count_models("{a; b; c}.")
8
>>> count_models("{a; b; c}.", limit=3)
3
>>> count_models("a :- not a.")
0
```

## 2. ¿Más de N?

Implementa `has_more_than(program, n)`.

- Devuelve `True` si el programa tiene **estrictamente más** de `n` answer sets.
- No enumeres todos los modelos: pide solo los necesarios para responder.

```python
>>> has_more_than("{a; b; c}.", 8)
False
>>> has_more_than("{a; b; c}.", 7)
True
>>> has_more_than("a.", 0)
True
```

## 3. El veredicto completo

Implementa `solve_status(program, limit=0, interrupt=False)`.

Devuelve un diccionario con cuatro claves:

| clave | valor |
|---|---|
| `"satisfiable"` | `True`, `False` o `None`, tal como lo da el `SolveResult` |
| `"exhausted"` | si la búsqueda exploró todo el espacio |
| `"interrupted"` | si la búsqueda fue interrumpida |
| `"models"` | cuántos modelos se encontraron |

Si `interrupt` es `True`, llama a `Control.interrupt()` justo antes de `solve`.

```python
>>> solve_status("{a}.")
{'satisfiable': True, 'exhausted': True, 'interrupted': False, 'models': 2}
>>> solve_status("{a; b; c}.", limit=2)
{'satisfiable': True, 'exhausted': False, 'interrupted': False, 'models': 2}
>>> solve_status("{a; b; c}.", interrupt=True)
{'satisfiable': None, 'exhausted': False, 'interrupted': True, 'models': 0}
```

## 4. El orden de los callbacks

Implementa `event_log(program, limit=0)`.

- Pasa a `solve` los callbacks `on_model`, `on_finish` y `on_last`.
- Cada uno añade una entrada a una lista, en el momento en que se ejecuta:
  - `on_model` añade `"model N"`, donde `N` es `model.number`;
  - `on_finish` añade `"finish R"`, donde `R` es `str(resultado)`;
  - `on_last` añade `"last N"`.
- Devuelve la lista.

```python
>>> event_log("a :- not a.")
['finish UNSAT']
```

El orden completo para un programa satisfacible es parte de lo que tienes que descubrir: no lo supongas, déjalo salir.
