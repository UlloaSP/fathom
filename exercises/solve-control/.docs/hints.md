# Pistas

## General

- `model.context.symbolic_atoms` es la tabla de átomos. `by_signature(name, arity)` filtra por firma, y cada elemento tiene `.symbol` y `.literal`.
- Trabaja con literales enteros: evitas la trampa de los símbolos inexistentes y `model.is_true(literal)` te da el valor de cada uno.
- `add_clause(lits)`: al menos uno verdadero. `add_nogood(lits)`: no todos verdaderos.
- Si `on_model` devuelve `False`, la búsqueda se detiene.

## 1. Proyección a mano

- Para cada átomo de la firma, el literal que lo «cambia» es `-lit` si ahora es verdadero y `lit` si es falso. La cláusula de bloqueo es la lista de todos ellos.
- Si la firma no tiene átomos, la cláusula sería vacía. Devuelve `False` antes de añadirla.

## 2. Proyección de clasp

- `clingo.Control(["0", "--project"])`.
- Después del grounding, `ctl.add_project([...])` con los símbolos de la firma, sacados de `ctl.symbolic_atoms.by_signature(...)`.
- `symbol.match(name, arity)` dice si un símbolo tiene esa firma.

## 3. Modelos mínimos

- El nogood es la lista de literales de los átomos de la firma que son verdaderos en el modelo.
- Guarda las proyecciones como `frozenset` para poder compararlas con `<` (subconjunto estricto).
- Al terminar, descarta las que tengan un subconjunto estricto entre las encontradas.

## 4. Consecuencias valientes a mano

- Recorre `model.context.symbolic_atoms` entero en cada modelo. Guarda los literales vistos como verdaderos y un diccionario de literal a nombre.
- La cláusula contiene los literales de los átomos falsos que aún no has visto.
- Usa una variable para saber si `on_model` llegó a ejecutarse.

## 5. Consecuencias prudentes a mano

- En el primer modelo, los candidatos son todos sus átomos verdaderos. En los siguientes, filtra con `model.is_true`.
- La cláusula es `[-lit for lit in candidatos]`: al menos un candidato debe ser falso.
- Si los candidatos se quedan vacíos, la respuesta es `[]` y puedes parar.
