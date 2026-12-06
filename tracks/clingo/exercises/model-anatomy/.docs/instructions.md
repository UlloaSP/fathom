# Instrucciones

Vas a escribir cinco funciones en `model_anatomy.py`. Cada una pregunta algo distinto a los modelos de un programa. Como siempre, todo lo que devuelvas debe estar ordenado, para no depender del orden en que clingo encuentra los modelos.

## 1. Radiografía completa

Implementa `anatomy(program)`.

- Para cada answer set, devuelve un `dict` con cuatro claves:
  - `"atoms"`: todos los átomos verdaderos;
  - `"terms"`: los términos de `#show termino : cuerpo.` que se muestran;
  - `"shown"`: lo que imprimiría clingo;
  - `"false"`: los átomos falsos del programa ground.
- Cada valor es una lista ordenada de cadenas.
- Ordena la lista de `dict` por la clave `"atoms"`.

```python
>>> anatomy("{a}. b :- not a. #show x : a.")
[{'atoms': ['a'], 'terms': ['x'], 'shown': ['a', 'x'], 'false': ['b']},
 {'atoms': ['b'], 'terms': [], 'shown': ['b'], 'false': ['a']}]
```

## 2. ¿En cuántos modelos está?

Implementa `count_models_with(program, atom)`.

- `atom` es un átomo escrito como texto, por ejemplo `"q(1)"` o `'name("Ada")'`.
- Devuelve el número de answer sets en los que ese átomo es verdadero.
- Un átomo que no aparece en el programa está en cero modelos.
- Un término mostrado con `#show` **no** es un átomo: debe contar cero.

## 3. Tabla de verdad por literales

Implementa `truth_table(program, literals)`.

- `literals` es una lista de cadenas: cada una es un átomo (`"a"`, `"p(1)"`) o su negación (`"not a"`).
- Para cada answer set, devuelve una tupla de booleanos con el valor de cada literal, en el mismo orden que `literals`.
- Resuélvelo con literales de programa y `Model.is_true`, no con `contains`.
- Un átomo que no existe tras el grounding es falso, y su negación, verdadera.
- Devuelve la lista de tuplas ordenada.

```python
>>> truth_table("{a}. b :- not a.", ["a", "not b"])
[(False, False), (True, True)]
```

## 4. Consecuencias

Implementa `consequences(program, kind)`.

- Con `kind == "brave"`, devuelve los símbolos visibles que son verdaderos en **algún** answer set.
- Con `kind == "cautious"`, los que son verdaderos en **todos**.
- Usa el modo de enumeración de clasp, no calcules la unión o la intersección a mano.
- Devuelve una lista ordenada de cadenas, o `None` si el programa no tiene answer sets.
- Cualquier otro valor de `kind` lanza `ValueError`.

```python
>>> consequences("1 { a; b } 2. c.", "cautious")
['c']
```

## 5. Metadatos

Implementa `model_metadata(program, threads=1)`.

- Resuelve el programa con `threads` hilos y enumera todos los modelos.
- Para cada modelo, devuelve un `dict` con:
  - `"number"`: su número de modelo;
  - `"thread_id"`: el hilo que lo encontró;
  - `"type"`: el nombre del `ModelType` como cadena, por ejemplo `"StableModel"`.
- Ordena la lista por `"number"`.
