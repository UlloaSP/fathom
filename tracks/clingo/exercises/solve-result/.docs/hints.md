# Pistas

## General

- `clingo.Control([f"--models={limit}"])` traduce el parámetro `limit` directamente a la opción de clingo.
- Ninguna tarea necesita los símbolos de los modelos, solo cuántos hay o su número de orden.

## 1. Contar modelos

- Un contador con `nonlocal` dentro de un `on_model` definido como función anidada es la forma más clara.
- No hace falta convertir nada: el `Model` ni siquiera tiene que salir del callback.

## 2. ¿Más de N?

- Pedir `n` modelos no basta: si hay exactamente `n`, la búsqueda se para en el límite sin saber si había más.
- Pide `n + 1` y mira cuántos llegan.

## 3. El veredicto completo

- Las propiedades del `SolveResult` ya tienen los nombres de las claves.
- `ctl.interrupt()` antes de `solve` deja la interrupción pendiente para la búsqueda siguiente.
- No conviertas `satisfiable` con `bool(...)`: el `None` es parte de la respuesta.

## 4. El orden de los callbacks

- Las tres lambdas pueden compartir la misma lista con `events.append(...)`.
- `append` devuelve `None`, así que una lambda de `on_model` que solo hace `append` no detiene la búsqueda.
- `str(result)` da `SAT`, `UNSAT` o `UNKNOWN`.
