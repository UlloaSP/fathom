# Pistas

## General

- `clingo.parse_term("pick(gpu)")` convierte texto en un `Symbol`. Separa antes el prefijo `"not "`.
- `ctl.symbolic_atoms[simbolo]` devuelve un `SymbolicAtom` (con `.literal`) o `None` si el átomo no existe.
- Las suposiciones solo valen durante una llamada a `solve`.

## 1. ¿Y si…?

- Antes de resolver, comprueba cada átomo en `symbolic_atoms`. Si uno de `true_atoms` es `None`, ya sabes la respuesta. Si uno de `false_atoms` es `None`, no lo incluyas en las suposiciones: clingo lo convertiría en el literal `1`, que es el de algún otro átomo.
- `ctl.solve(assumptions=[...]).satisfiable`.

## 2. Todos los modelos que cumplen

- El literal de `not a` es `-literal_de_a`.
- No olvides `["0"]` en el Control para enumerar todos los modelos.

## 3. ¿Por qué no?

- `on_core` recibe una secuencia de enteros. Cópiala con `list(...)` dentro del callback.
- Construye un diccionario de literal a texto recorriendo `ctl.symbolic_atoms`: para cada átomo, `literal → "a"` y `-literal → "not a"`.
- Un `SAT` no llama a `on_core`. Un `UNSAT` sin suposiciones culpables lo llama con una lista vacía.

## 4. La explicación mínima

- Empieza con el núcleo de clasp, no con todas las suposiciones: ya es más pequeño.
- Prueba a quitar cada literal. Si el resto sigue siendo insatisfacible, sobraba.
- Un literal que resultó imprescindible lo sigue siendo en cualquier subconjunto: no hace falta volver a comprobarlo.
- Cada resultado insatisfacible trae su propio núcleo, que puede descartar varios literales a la vez.
- Reutiliza el mismo Control para todas las comprobaciones.

## 5. Muchas preguntas, un grounding

- Crea el Control y haz el grounding fuera del bucle de consultas.
- Dentro del bucle, solo construye las suposiciones y llama a `solve`.
