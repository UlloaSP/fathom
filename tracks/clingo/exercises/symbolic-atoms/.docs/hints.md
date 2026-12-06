# Pistas

## General

- Las cuatro tareas empiezan igual: `Control`, `add`, `ground`. Sácalo a una función auxiliar.
- `ctl.symbolic_atoms` se puede recorrer directamente; cada elemento es un `SymbolicAtom`.

## 1. La tabla completa

- Comprueba `is_fact` antes que `is_external`.
- Los pares de Python se ordenan primero por el primer elemento, que es lo que piden los tests.

## 2. Firmas vacías

- `ctl.symbolic_atoms.signatures` devuelve tripletas `(nombre, aridad, positivo)`.
- `by_signature(nombre, aridad, positivo)` devuelve un iterador. Para saber si está vacío, `any(True for _ in ...)` o `next(iter(...), None) is None`.

## 3. Literales

- `clingo.parse_term(texto)` convierte el texto en `Symbol`, incluida la negación clásica: `parse_term("-q(1)")`.
- `ctl.symbolic_atoms[símbolo]` devuelve `None` si el átomo no está. No lanza `KeyError`.

## 4. Lo que aprende el solver

- Calcula la primera lista **antes** de llamar a `solve`.
- `ctl.solve()` sin argumentos sirve: no necesitas los modelos, solo que el solver trabaje.
- Después, `ctl.cleanup()` y vuelve a recorrer la tabla.
