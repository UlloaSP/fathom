# Instrucciones

Vas a escribir cuatro funciones en `hello_control.py`. Todas reciben un programa ASP y devuelven sus answer sets como listas de cadenas, para que los resultados se puedan comparar sin depender del orden en que clingo los encuentra.

## 1. Todos los answer sets

Implementa `answer_sets(program)`.

- Devuelve **todos** los answer sets del programa.
- Cada answer set es una lista con los símbolos **visibles** (los que respeta `#show`) convertidos con `str` y ordenada.
- La lista de answer sets también va ordenada.
- Un programa insatisfacible devuelve `[]`. El programa vacío tiene un modelo vacío: `[[]]`.
- Si el programa tiene un error de sintaxis, deja que se propague el `RuntimeError` de clingo.

```python
>>> answer_sets("{a}.")
[[], ['a']]
>>> answer_sets("p(1..3). q(X) :- p(X), X > 1. #show q/1.")
[['q(2)', 'q(3)']]
```

## 2. Solo el primero

Implementa `first_answer_set(program)`.

- Pide a clingo **un solo** modelo y devuélvelo con el mismo formato que en la tarea 1.
- Si el programa no tiene modelos, devuelve `None`. Cuidado: un modelo vacío (`[]`) no es lo mismo que la ausencia de modelos.

```python
>>> first_answer_set("a. :- a.")
None
>>> first_answer_set("{a}. :- a.")
[]
```

## 3. Desde ficheros

Implementa `answer_sets_from_files(paths)`.

- `paths` es un iterable de rutas, como `str` o como `pathlib.Path`.
- Carga todos los ficheros en el **mismo** `Control` y devuelve los answer sets con el formato de la tarea 1.
- Si un fichero no existe, deja que se propague el `RuntimeError`.

## 4. Lo que `#show` esconde

Implementa `all_atoms(program)`.

- Igual que la tarea 1, pero cada answer set contiene **todos los átomos verdaderos**, estén o no ocultos por `#show`.
- Los términos añadidos con `#show termino.` no son átomos y no deben aparecer.

```python
>>> all_atoms("p(1..2). q(X) :- p(X). #show q/1.")
[['p(1)', 'p(2)', 'q(1)', 'q(2)']]
```
