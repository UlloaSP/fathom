# Pistas

## General

- Construye en `init` dos diccionarios: `literal → conjunto de valores` y `valor → lista de literales`. Durante la búsqueda no podrás traducir átomos.
- Un mismo literal puede representar varios átomos. Si dos átomos con el **mismo** valor comparten literal, ese literal solo ya viola la restricción: `init.add_clause([-lit])`.

## 1. Detectar conflictos y deshacer

- `atom.symbol.arguments[1]` es el valor.
- `init.add_watch(lit)` para cada literal distinto.
- `state = self.state[control.thread_id]` al principio de `propagate`; `state = self.state[thread_id]` en `undo`.
- El patrón de salida: `if not control.add_nogood([owner, lit]) or not control.propagate(): return`.
- En `undo`: `if state.get(value) == lit: del state[value]`. La comprobación importa cuando `propagate` salió a mitad de la lista.

## 2. Deducir

- Itera sobre `literales_del_valor[value]` y salta `lit` y los que `assignment.is_false(other)`.
- `control.add_clause([-lit, -other])` seguido de `control.propagate()`, con el mismo patrón de salida.

## 3. Resolver

- Igual que `solve_at_most` del ejercicio anterior, cambiando el propagador.

## 4. Medir

- Tras `ctl.solve()`, el contador está en `ctl.statistics["solving"]["solvers"]["conflicts"]`.
- Es un `float`: conviértelo con `int(...)`.
