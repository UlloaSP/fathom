# Instrucciones

Vas a escribir cuatro funciones de análisis en `ast_parsing.py`. Ninguna crea un `Control`: todo el trabajo ocurre sobre el árbol que devuelve `clingo.ast.parse_string`.

## 1. Qué sentencias hay

Implementa `statement_types(program)`.

- Devuelve, en orden, el nombre del tipo de cada sentencia que recibe el callback: `"Rule"`, `"Program"`, `"ShowSignature"`, `"Comment"`…
- Incluye el `#program base.` implícito y los comentarios: se trata de ver exactamente lo que entrega el parser.

```python
>>> statement_types("a. #show a/0.")
['Program', 'Rule', 'ShowSignature']
>>> statement_types("")
['Program']
```

## 2. Dónde aparece un predicado

Implementa `occurrences(program, name)`.

- Devuelve una lista ordenada de pares `(línea, columna)` con la posición inicial de cada **átomo** cuyo predicado se llama `name`, sea cual sea su aridad.
- Un término que se llame igual no cuenta: en `q(p)` no hay ningún átomo `p`.
- Busca en todo el programa: cabezas, cuerpos, condiciones y agregados.
- Basta con átomos sin negación clásica; los pools no aparecen en los tests de esta tarea.

```python
>>> occurrences("p(1).\nq(X) :- p(X), r(X).", "p")
[(1, 1), (2, 9)]
```

## 3. Qué se define y qué se usa

Implementa `signatures(program)`.

- Devuelve `{"head": {...}, "body": {...}}` con las firmas de los predicados que aparecen en las cabezas y en los cuerpos de las **reglas**. Ignora el resto de sentencias.
- Una firma es `"nombre/aridad"`. Con negación clásica lleva un guion delante: `"-b/0"`.
- Un pool como `p(1;2,3)` aporta una firma por alternativa: `"p/1"` y `"p/2"`.
- Dentro de una cabeza, la **condición** de un literal condicional cuenta como cuerpo: en `{ assign(X,C) : color(C) }`, `assign/2` es cabeza y `color/1` es cuerpo. Lo mismo vale para los agregados de cabeza (`#count { X : p(X) : d(X) }`).
- Todo lo que hay en el cuerpo, incluidas las condiciones de los agregados, es cuerpo.

```python
>>> signatures("{ assign(X,C) : color(C) } = 1 :- node(X).")
{'head': {'assign/2'}, 'body': {'color/1', 'node/1'}}
```

## 4. Variables por regla

Implementa `rule_variables(program)`.

- Para cada **regla**, en orden de aparición, devuelve la lista ordenada y sin repeticiones de los nombres de sus variables.
- Descarta la variable anónima `_`.
- Un hecho produce una lista vacía. Las sentencias que no son reglas no producen nada.

```python
>>> rule_variables("p(X) :- q(X,Y).\na.\n:- r(_,Z).")
[['X', 'Y'], [], ['Z']]
```
