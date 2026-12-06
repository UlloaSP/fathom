# Pistas

## General

- `clingo.parse_term("q(2)")` convierte el texto de un átomo en `Symbol`.
- Las asignaciones son estado del `Control`. No vuelvas a llamar a `ground` entre escenarios.

## 1. Escenarios

- El bucle es: para cada escenario, aplicar sus asignaciones con `assign_external` y después resolver.
- `ctl.assign_external(símbolo, None)` deja el átomo libre.
- Los diccionarios de Python conservan el orden de inserción, así que recorrerlos con `.items()` respeta el orden del escenario.

## 2. Liberar

- `ctl.release_external(símbolo)`.
- Comprueba explícitamente el tipo del valor: `value is None or isinstance(value, bool)`. Una cadena como `"maybe"` es *truthy* y clingo la trataría como `True` sin decir nada.

## 3. Por literal

- `ctl.symbolic_atoms[símbolo]` devuelve un `SymbolicAtom` o `None`.
- El `SymbolicAtom` tiene `literal` (un entero positivo) e `is_external`.
- `assign_external(-literal, True)` hace **falso** el átomo.

## 4. El panel de control

- Para `externals()`, recorre `ctl.symbolic_atoms` y quédate con los que tienen `is_external`.
- Para `set`, consulta la tabla antes de asignar. Así sabes qué devolver y evitas el silencio de `assign_external`.
- Reutiliza la función que aplica un valor (tareas 1 y 2) en lugar de duplicarla.
