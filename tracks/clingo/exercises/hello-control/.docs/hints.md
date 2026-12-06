# Pistas

## General

- El ciclo siempre es el mismo: `Control(args)` → `add` o `load` → `ground` → `solve`.
- El `Model` deja de ser válido en cuanto termina `on_model`. Convierte los símbolos en cadenas **dentro** del callback.

## 1. Todos los answer sets

- `clingo.Control(["0"])` pide todos los modelos.
- `ctl.add(program)` es el atajo de `ctl.add("base", [], program)`.
- `model.symbols()` sin argumentos devuelve `[]`. Necesitas `shown=True`.
- `sorted(str(s) for s in ...)` resuelve el orden interior, y `sorted(lista_de_listas)` el exterior.

## 2. Solo el primero

- Un `Control()` sin argumentos ya se detiene en el primer modelo.
- Para distinguir “sin modelos” de “modelo vacío”, mira si `on_model` llegó a ejecutarse o usa el `SolveResult` que devuelve `solve` (lo verás a fondo en el siguiente ejercicio).

## 3. Desde ficheros

- `ctl.load(ruta)` espera un `str`. Convierte los `Path` con `str(...)`.
- Llama a `load` una vez por fichero, y a `ground` una sola vez al final.

## 4. Lo que `#show` esconde

- Mira la tabla de indicadores de `Model.symbols` en la introducción. `atoms=True` es lo que buscas, y no lo combines con `shown` ni con `terms`.
