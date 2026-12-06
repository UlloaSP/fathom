# Instrucciones

Vas a escribir cuatro transformaciones y una función que las ejecuta. Las cuatro primeras reciben un programa y devuelven el programa transformado como lista de cadenas: `str()` de cada sentencia, en orden, incluido el `#program base.` implícito. Así los tests comparan texto normalizado y no dependen de cómo construyas los nodos.

## 1. Renombrar un predicado

Implementa `rename_predicate(program, old, new)`.

- Cambia el nombre del predicado `old` por `new` en todos los **átomos**, sea cual sea su aridad.
- Contempla la negación clásica (`-p(2)`) y los pools (`p(3;4)`).
- Los términos que se llamen `old` no cambian: `p(p(1))` pasa a `r(p(1))`.
- Actualiza también `#show old/n.`. Un `#show p(X) : p(X).` solo cambia en la condición.
- Las demás sentencias (comentarios, `#external`…) pasan tal cual, salvo los átomos que contengan.

```python
>>> rename_predicate("q(X) :- p(X), not p(X+1). #show p/1.", "p", "r")
['#program base.', 'q(X) :- r(X); not r((X+1)).', '#show r/1.']
```

## 2. Añadir un argumento

Implementa `add_argument(program, signature, term)`.

- `signature` tiene la forma `"nombre/aridad"`, por ejemplo `"at/2"`. Solo cambian los átomos con ese nombre **y** esa aridad.
- `term` es un término en sintaxis ASP (`"t"`, `"S"`, `"f(0)"`) que se añade como **último** argumento.
- Un `#show at/2.` pasa a `#show at/3.`.
- Contempla negación clásica y pools como en la tarea 1.

```python
>>> add_argument("at(r,1). move(X) :- at(X,1), not at(X,2,3).", "at/2", "t")
['#program base.', 'at(r,1,t).', 'move(X) :- at(X,1,t); not at(X,2,3).']
```

## 3. Añadir un literal a cada regla

Implementa `add_body_literal(program, literal)`.

- `literal` es un literal en sintaxis ASP (`"not off"`, `"X > 2"`).
- Añádelo al **final** del cuerpo de **cada regla**: hechos, reglas normales, restricciones y elecciones.
- Las sentencias que no son reglas no cambian.

```python
>>> add_body_literal("a. :- c. #show a/0.", "not off")
['#program base.', 'a :- not off.', '#false :- c; not off.', '#show a/0.']
```

## 4. Relajar

Implementa `relax(program)`.

- Elimina las **restricciones** (reglas con cabeza `#false`) por completo: no deben aparecer en la lista.
- En las reglas que quedan, elimina los literales del cuerpo con `not` o con `not not`.
- Las demás sentencias pasan tal cual.

```python
>>> relax("a :- not b. :- a, b. c :- a, not not d.")
['#program base.', 'a.', 'c :- a.']
```

## 5. Resolver lo transformado

Implementa `answer_sets_after(program, transform)`.

- `transform` es cualquier objeto invocable que recibe una sentencia y devuelve una sentencia o `None`. Puede ser una función o una instancia de `Transformer`.
- Analiza `program`, aplica `transform` a cada sentencia, descarta las que den `None` y añade las demás a un `Control(["0"])` con `ProgramBuilder`.
- Haz el grounding de la parte `base`, resuelve y devuelve todos los answer sets con el formato de `hello-control`: listas ordenadas de símbolos visibles como cadenas, también ordenadas entre sí.

```python
>>> answer_sets_after("{q(1..2)}. :- q(1). #show q/1.", lambda s: s)
[[], ['q(2)']]
```
