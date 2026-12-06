# Instrucciones

Vas a escribir en `solver_config.py` una pequeña capa sobre `Control.configuration` que lo recorre, lo documenta y lo modifica por rutas con puntos, como `"solve.models"` o `"solver.1.heuristic"`. Después la usarás para dos cosas que solo se pueden hacer configurando el solver: calcular consecuencias y dar una heurística distinta a cada hilo.

## 1. Aplanar el árbol

Implementa `config_tree(ctl)`.

- Devuelve un diccionario con **una entrada por hoja** de la configuración de `ctl`.
- La clave es la ruta con puntos desde la raíz. Los elementos de un array usan su índice como segmento: `solver.0.heuristic`, `solver.1.heuristic`.
- El valor es exactamente lo que devuelve clingo: una cadena, o `None` si la hoja no tiene valor.

```python
>>> tree = config_tree(clingo.Control(["0"]))
>>> tree["solve.models"]
'0'
>>> tree["tester.configuration"] is None
True
```

## 2. Documentación por ruta

Implementa `describe(ctl, path)`.

- Devuelve la descripción de la hoja `path`, tal como la da clingo.
- La ruta puede atravesar arrays (`"solver.1.heuristic"`) y puede ser una hoja de la raíz (`"stats"`).
- Si cualquier segmento no existe, o si la ruta continúa más allá de una hoja, lanza `KeyError`.

```python
>>> describe(clingo.Control(), "solve.models")
'Compute at most %A models (0 for all)\n'
```

## 3. Asignar opciones

Implementa `set_options(ctl, options)`.

- `options` es un diccionario `ruta -> valor`. Los valores pueden ser `str`, `int` o `bool`.
- Los booleanos se escriben como `"1"` y `"0"`; el resto, con `str`.
- Ruta inexistente: `KeyError`.
- Valor rechazado por clingo: `ValueError` cuyo mensaje incluya la ruta.

```python
>>> ctl = clingo.Control()
>>> set_options(ctl, {"solve.models": 0, "asp.no_ufs_check": True})
>>> ctl.configuration.asp.no_ufs_check
'1'
```

## 4. Consecuencias

Implementa `consequences(program, mode)`.

- `mode` es `"brave"` o `"cautious"`. Cualquier otro valor: `ValueError`.
- Configura el `Control` **a través del árbol** (no con argumentos del constructor) para que clasp calcule las consecuencias.
- Devuelve la lista ordenada de los símbolos visibles del resultado final.
- Si el programa no tiene answer sets, lanza `ValueError`.

```python
>>> consequences("1 { a; b } 1. c. d :- a.", "brave")
['a', 'b', 'c', 'd']
>>> consequences("1 { a; b } 1. c. d :- a.", "cautious")
['c']
```

## 5. Una heurística por hilo

Implementa `thread_heuristics(heuristics)`.

- Crea un `Control` con tantos hilos como elementos tenga `heuristics`.
- Asigna `heuristics[i]` como heurística del hilo `i`.
- Devuelve las heurísticas de todos los hilos tal como las lee de vuelta la configuración (clingo las normaliza, así que `"berkmin"` puede volver como `"berkmin,0"`).
