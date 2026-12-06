# Pistas

## General

- Un solo `Control` para todo el bucle. Si creas uno por vuelta, los tests lo detectan.
- El átomo que guarda la meta es `Function("query", [Number(t)])`.

## 1. Las partes de cada paso

- Son dos casos: `t == 0` y el resto. Los argumentos van en listas de `Symbol`: `[Number(t)]`.

## 2. El bucle

- El orden dentro de cada vuelta es: `ground`, `assign_external(query, True)`, `solve`.
- Copia los símbolos del modelo a cadenas **dentro** de `on_model`.
- Tras un UNSAT, `release_external(query)`. Si lo olvidas, el bucle nunca encontrará plan, salvo que la meta se cumpla en el instante 0.
- `result.satisfiable` te dice si hubo modelo.

## 3. El robot

- Construye los hechos con `Function` y `Number`, y conviértelos a texto con `f"{símbolo}."`.
- Para meterlos en `base` puedes añadir el texto con `ctl.add("base", [], ...)`, pero aquí no tienes el `Control`: `solve_incremental` recibe texto. Basta con concatenar al programa `"#program base."` seguido de los hechos.
- Para decodificar, `clingo.parse_term(texto)` y luego `atom.arguments`. Ordena por `time.number`, no por la cadena.

## 4. Un horizonte mínimo

- Junta en una lista las partes de los pasos `0 … min_horizon − 1` y pásalas a un único `ground`.
- No hace falta tocar los `query(t)` de esos pasos: por defecto son falsos.
- Después, el bucle empieza en `t = min_horizon`.
