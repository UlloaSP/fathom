# Pistas

## General

- Hereda de `clingo.Observer` e implementa solo los métodos que necesites; el resto no hace nada.
- Registra el observador con `ctl.register_observer(obs)` **antes** de `ground`.
- Las cabezas y los cuerpos llegan como listas de enteros: positivos para átomos, negativos para `not`.

## 1. Contar sentencias

- Un `collections.Counter` en el observador simplifica el conteo.
- En `rule`, comprueba primero `choice`, después cabeza vacía, después más de una cabeza y después cuerpo vacío.
- Al final, construye el diccionario recorriendo las ocho claves para que todas estén, aunque valgan 0.

## 2. La tabla de salida

- Solo necesitas `output_atom(self, symbol, atom)`.
- `atom == 0` significa hecho.

## 3. Un `--text` casero

- Guarda las sentencias en el observador mientras llegan y dales formato **después** de `ground`, cuando ya puedes consultar `ctl.symbolic_atoms`.
- Construye un diccionario `número -> nombre` empezando por `{sa.literal: str(sa.symbol) for sa in ctl.symbolic_atoms}` y actualízalo con lo que recogiste de `output_atom`.
- `nombres.get(n, f"#{n}")` resuelve los auxiliares.
- Usa un `set` para eliminar repetidos y `sorted` al final. Los hechos llegan dos veces (como regla y como salida con átomo 0), y el `set` los une.
- Las llaves literales en un f-string se escriben dobles: `f"{lower} {{ {elems} }}"`.

## 4. Reglas por paso

- En `begin_step` pon el contador a cero; en `rule` y `weight_rule`, súmale uno; en `end_step`, añádelo a la lista.
- `end_step` solo llega cuando llamas a `solve`. Por eso hay que resolver después de cada grounding.
- `ctl.ground([("step", [clingo.Number(k)])])` instancia la parte con su parámetro.
