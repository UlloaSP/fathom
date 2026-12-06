# Pistas

## General

- Todo se extrae dentro de `on_model` (o de `on_last`). Fuera del callback, el `Model` ya no existe.
- `sorted(str(s) for s in simbolos)` sigue siendo tu mejor amigo.

## 1. Radiografía completa

- Una llamada a `symbols` por clave. Los indicadores se combinan como una unión, así que no los mezcles: `atoms=True` para `"atoms"`, `terms=True` para `"terms"`, y así.
- Los falsos son `atoms=True, complement=True`.
- `sorted(lista, key=lambda d: d["atoms"])`.

## 2. ¿En cuántos modelos está?

- `clingo.parse_term(atom)` convierte el texto en un `Symbol`. Hazlo una sola vez, fuera del callback.
- `model.contains(simbolo)` ya devuelve `False` para átomos inexistentes y para términos de `#show`.

## 3. Tabla de verdad por literales

- Separa el prefijo `"not "` y parsea el resto con `parse_term`.
- Dentro del callback, `model.context.symbolic_atoms[simbolo]` devuelve un `SymbolicAtom` con atributo `literal`, o `None` si el átomo no existe.
- La negación de un literal `l` es `-l`. `model.is_true(-l)` responde si `not átomo` es verdadero.

## 4. Consecuencias

- El modo se elige con el argumento `--enum-mode=brave` o `--enum-mode=cautious` del `Control`, junto a `"0"`.
- Solo el último modelo reportado es la respuesta. `ctl.solve(on_last=...)` te lo da directamente.
- Si `on_last` nunca se llamó, el programa es insatisfacible.

## 5. Metadatos

- `--parallel-mode=N` activa N hilos.
- `model.type` es un `ModelType`; su nombre está en `.name`.
