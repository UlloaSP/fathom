# Pistas

## General

- Con sentencias de optimización, cada llamada a `on_model` es una mejora sobre la anterior.
- `model.cost` es una lista; cópiala con `list(...)` si la vas a guardar.

## 1. El óptimo

- Guarda el último modelo que llegue a `on_model`, sobrescribiendo el anterior.
- La demostración no está en el modelo: está en el `SolveResult`. Mira `result.exhausted`.
- Si `on_model` nunca se llamó, el programa es insatisfacible.

## 2. Todos los óptimos

- `--opt-mode=optN` enumera todos los óptimos en una segunda fase.
- En esa fase, `model.optimality_proven` es `True`. Úsalo para filtrar: el primer óptimo aparece también, sin demostrar, al final de la primera fase.

## 3. La traza de la búsqueda

- Basta con un `on_model` que añada `list(m.cost)` a una lista.

## 4. Bajo una cota

- `--opt-mode=enum,` seguido de los números de la cota separados por comas.
- `",".join(str(b) for b in bound)` construye esa parte.

## 5. La mochila

- Genera un hecho por objeto. `str(clingo.String(nombre))` escribe el nombre como cadena de ASP con las comillas y los escapes correctos.
- Para la capacidad, una restricción con `#sum`. Para el valor, `#maximize`.
- Pon el nombre del objeto dentro de la tupla de `#sum` y de `#maximize`, no solo el peso o el valor.
- El valor total es `-model.cost[0]`, porque maximizar es minimizar el negativo. Si no se elige nada, el coste puede ser `[0]`.
- Para recuperar el nombre de `take("a")`, `simbolo.arguments[0].string`.
