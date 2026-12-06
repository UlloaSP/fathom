# Instrucciones

Los tests usan esta gramática, que define un `&sum` al estilo de clingcon:

```asp
#theory lin {
    term     { + : 1, binary, left; - : 1, binary, left; * : 2, binary, left; - : 3, unary };
    constant { - : 0, unary };
    &sum/0 : term, {<=, =, >=, <, >, !=}, constant, any
}.
```

Las tareas 1 y 2 reciben objetos `TheoryTerm` que los tests obtienen tras el grounding. Las tareas 3 y 4 reciben un programa completo, gramática incluida.

## 1. De término de teoría a Python

Implementa `term_to_python(term)`:

| `term.type` | resultado |
|---|---|
| `Number` | `int` |
| `Symbol` | `str` con su nombre (las cadenas conservan las comillas: `'"s"'`) |
| `Function` | tupla `(nombre, arg1, arg2, ...)`, también para los operadores |
| `Tuple` | `tuple` |
| `List` | `list` |
| `Set` | `frozenset` |

Los argumentos se convierten de forma recursiva. No evalúes nada: `-y` es `('-', 'y')` y `2*x(a)+1` es `('+', ('*', 2, ('x', 'a')), 1)`.

## 2. Evaluar

Implementa `evaluate(term, env=None)`, que calcula el valor entero de un término:

- `Number`: su valor.
- `Function` llamada `+`, `-` o `*` con dos argumentos: la operación sobre los argumentos evaluados.
- `Function` llamada `-` con un argumento: el opuesto.
- Cualquier otro `Symbol` o `Function`: se busca en `env` por su texto, `str(term)`. Si no está, lanza `KeyError`.

```text
2*x(a)+1-y   con env = {"x(a)": 5, "y": 4}   →   7
```

Recuerda que los negativos que salen del grounding (`W` con `w(-3)`) llegan como `-` unario.

## 3. Leer las restricciones

Implementa `read_constraints(program)`.

- Haz el grounding del programa y devuelve un diccionario por cada átomo `&sum` **con guarda**:

```python
{
    "atom": str(atom),
    "elements": [(terms, condition), ...],
    "op": "<=",
    "bound": 8,
}
```

- `terms` es el texto de la tupla del elemento: `",".join(str(t) for t in el.terms)`.
- `condition` es una tupla **ordenada** con el texto de cada literal de la condición: el átomo (`"take(a)"`) o `"not "` delante si es negativo (`"not q"`).
- `elements` va ordenada. `bound` es la guarda evaluada con `evaluate`.
- La lista completa va ordenada por `"atom"`.

## 4. Comprobar los modelos

Implementa `check(program)`, un comprobador de `&sum` que trabaja después de cada modelo.

- Para cada modelo, devuelve una tupla `(visibles, violados)`:
  - `visibles`: los símbolos visibles como cadenas, ordenados.
  - `violados`: el `str` de cada átomo `&sum` **activo** que no se cumple, ordenados.
- Un átomo está activo si su literal es verdadero en el modelo.
- La suma de un átomo es la suma de los valores del **primer término** de los elementos cuya condición se cumple. Un elemento sin condición siempre cuenta.
- La lista de resultados va ordenada.

Cuidado con el orden de las operaciones: los átomos de teoría dejan de ser válidos al llamar a `solve`.

```python
>>> check(THEORY + "{a}. &sum{ 2 : a } != 2. #show a/0.")
[([], []), (['a'], ['&sum{2: a}!=2'])]
```
