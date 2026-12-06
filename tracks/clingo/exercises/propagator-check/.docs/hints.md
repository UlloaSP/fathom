# Pistas

## General

- Un propagador es un objeto normal con métodos `init` y `check`. No necesitas heredar de ninguna clase.
- Recuerda el ciclo: `register_propagator` antes de `solve`; `init` se ejecuta al empezar `solve`.

## 1. El mapa de literales

- `init.symbolic_atoms.by_signature(name, arity)` da los átomos de la firma.
- `init.solver_literal(atom.literal)` traduce el literal de programa.
- El propagador auxiliar puede guardar el diccionario en un atributo. Léelo después de `solve`.

## 2. El propagador `AtMostK`

- `collections.Counter` es cómodo para «literal → número de átomos».
- `init.freeze_literal(lit)` para cada literal.
- En `check`, recorre los literales; acumula los verdaderos y su peso. En cuanto la suma pase de `k`, ya tienes la explicación mínima: la cláusula es la negación de los literales verdaderos acumulados hasta ese momento.
- `control.add_clause([-l for l in verdaderos])`. Después, `return`, haya devuelto `True` o `False`.

## 3. Modos de comprobación

- Inicializa los contadores en `__init__`.
- `control.assignment.is_total` te dice en qué caso estás.
- El modo se fija en `init`: `init.check_mode = self.mode`.

## 4. Todo junto

- Argumentos: `["0"]` más, si hace falta, `f"--parallel-mode={threads}"`.
- Usa `model.symbols(shown=True)` y convierte a cadenas dentro del callback.
