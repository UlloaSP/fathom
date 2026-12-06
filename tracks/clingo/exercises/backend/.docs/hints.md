# Pistas

## General

- Todo el trabajo con el backend va dentro de `with ctl.backend() as backend:`. Resuelve **después** de salir del bloque.
- `add_atom(símbolo)` devuelve el número del átomo; `-número` es su negación en un cuerpo.
- Para todos los modelos: `clingo.Control(["0"])`.

## 1. Una regla de elección

- `backend.add_rule(lista_de_átomos, choice=True)` es `{ ... }.` Sin `choice=True` sería una disyunción.
- `add_atom` devuelve el mismo número para el mismo símbolo, así que los repetidos se resuelven solos.

## 2. Hacer el grounding tú

- `clingo.Function("reach", [clingo.Number(n)])` construye el símbolo `reach(n)`.
- Un hecho es una regla con cuerpo vacío: `add_rule([átomo])`.
- Para decodificar el modelo: `símbolo.arguments[0].number`.

## 3. Al menos k

- `aux = backend.add_atom()` crea un átomo sin símbolo, que no se muestra.
- `add_weight_rule([aux], k, [(a, 1) for a in átomos])` define `aux` cuando hay al menos `k` verdaderos.
- La regla de peso solo **define** `aux`. Falta exigirlo: `add_rule([], [-aux])`, es decir, `:- not aux.`

## 4. Optimizar

- Reutiliza el patrón de la tarea 3 y añade `add_minimize(0, [(átomo, coste), ...])`.
- Sin argumentos, el `Control` informa de cada mejora hasta el óptimo: quédate con el **último** modelo.
- `model.cost` es una lista con un coste por prioridad. Con una sola prioridad, `model.cost[0]`.
- El `SolveResult` te dice si había alguna solución.

## 5. Texto y backend juntos

- `ctl.symbolic_atoms[clingo.parse_term(texto)]` devuelve el átomo simbólico o `None`.
- Su `.literal` es el número que necesitas en el cuerpo de la restricción: `add_rule([], [literal])` es `:- átomo.`
