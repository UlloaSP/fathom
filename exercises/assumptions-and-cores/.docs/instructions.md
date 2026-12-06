# Instrucciones

Vas a escribir cinco funciones en `assumptions_cores.py`. En todas, los literales se escriben como texto: un átomo (`"a"`, `"pick(gpu)"`) o su negación con el prefijo `not ` (`"not d"`).

## 1. ¿Y si…?

Implementa `check_with(program, true_atoms, false_atoms)`.

- Devuelve `True` si el programa tiene algún answer set en el que todos los átomos de `true_atoms` son verdaderos y todos los de `false_atoms` son falsos.
- Usa suposiciones de la forma `(Symbol, bool)`.
- Un átomo que no existe tras el grounding no puede ser verdadero: si aparece en `true_atoms`, la respuesta es `False`. En `false_atoms` no debe tener ningún efecto. Lee en la introducción por qué no basta con pasárselo a clingo.

```python
>>> check_with("{a; b}. :- a, b.", ["a", "b"], [])
False
>>> check_with("{a; b}. :- a, b.", ["a"], ["fantasma"])
True
```

## 2. Todos los modelos que cumplen

Implementa `models_under(program, literals)`.

- Devuelve **todos** los answer sets que cumplen todos los literales, como listas ordenadas de cadenas, ordenadas.
- Esta vez, pasa las suposiciones como **literales de programa enteros**, obtenidos de `symbolic_atoms`.
- Mismas reglas para átomos inexistentes que en la tarea 1.

```python
>>> models_under("{a; b}. c :- a, b.", ["not a", "b"])
[['b']]
```

## 3. ¿Por qué no?

Implementa `explain(program, assumptions)`.

- Resuelve con las suposiciones dadas (todas sobre átomos que existen).
- Si el resultado es satisfacible, devuelve `None`.
- Si no, devuelve el núcleo que da clingo traducido a texto (`"a"`, `"not d"`) y ordenado.
- Si el programa es insatisfacible sin suposiciones, el núcleo es `[]`.

```python
>>> explain("{a; b; c; d}. :- a, b. :- c, not d.", ["c", "not d"])
['c', 'not d']
```

## 4. La explicación mínima

Implementa `minimal_explanation(program, assumptions)`.

- Igual que la tarea 3, pero el núcleo devuelto debe ser **mínimo**: si quitas cualquiera de sus literales, el resto debe ser satisfacible.
- Si hay varios núcleos mínimos, vale cualquiera.
- Devuelve `None` si las suposiciones son satisfacibles.

```python
>>> minimal_explanation("{a; b; c; d}. :- a, b. :- c, not d.", ["a", "c", "not d", "b"])
['a', 'b']          # o ['c', 'not d']
```

## 5. Muchas preguntas, un grounding

Implementa `answer_queries(program, queries)`.

- `queries` es una lista de consultas; cada consulta es una lista de literales.
- Devuelve una lista de booleanos: si cada consulta es satisfacible.
- Usa **un único** `Control` y **una única** llamada a `ground` para todas las consultas. Un test lo comprueba.
- Mismas reglas para átomos inexistentes que en la tarea 1.
