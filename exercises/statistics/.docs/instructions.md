# Instrucciones

Vas a escribir en `solver_stats.py` cuatro funciones: una para manejar el árbol de estadísticas, otra que resume una ejecución, otra que explora los niveles de detalle y una última que publica estadísticas propias a lo largo de varias llamadas a `solve`.

## 1. Aplanar el árbol

Implementa `flatten(stats)`.

- Recibe un árbol de diccionarios y listas anidados con valores numéricos, como el que devuelve `ctl.statistics`.
- Devuelve un diccionario plano `ruta -> valor`. La ruta une las claves con puntos; los elementos de una lista usan su índice.
- Las listas y los diccionarios vacíos no aportan ninguna entrada.

```python
>>> flatten({"summary": {"costs": [3.0, 1.0], "call": 0.0}})
{'summary.costs.0': 3.0, 'summary.costs.1': 1.0, 'summary.call': 0.0}
```

## 2. Un informe legible

Implementa `solve_report(program)`.

- Resuelve el programa pidiendo **todos** los modelos.
- Devuelve un diccionario con estas claves, ya convertidas a tipos de Python adecuados:

| clave | tipo | de dónde sale |
|---|---|---|
| `result` | `str` | `summary.result` traducido a `"SAT"`, `"UNSAT"` o `"UNKNOWN"` |
| `exhausted` | `bool` | `summary.exhausted` |
| `models` | `int` | `summary.models.enumerated` |
| `optimal` | `int` | `summary.models.optimal` |
| `costs` | `list[int]` | `summary.costs` |
| `atoms` | `int` | `problem.lp.atoms` |
| `rules` | `int` | `problem.lp.rules` |
| `choices` | `int` | `solving.solvers.choices` |
| `conflicts` | `int` | `solving.solvers.conflicts` |

```python
>>> solve_report("{a; b; c}. :- a, b.")["models"]
6
```

## 3. Niveles de detalle

Implementa `stats_at_level(program, level, threads=1)`.

- Crea un `Control` que pida todos los modelos y use `threads` hilos.
- Fija el nivel de estadísticas a `level` **a través de la configuración**, no con argumentos del constructor.
- Resuelve y devuelve `ctl.statistics` sin modificar.

Los tests comprueban qué secciones aparecen en cada nivel (0, 1 y 2).

## 4. Estadísticas de usuario

Implementa `track_rounds(program, rounds)`.

- Usa **un solo** `Control`: añade y haz el grounding del programa una vez.
- `rounds` es una lista de rondas. Cada ronda es una lista de átomos en texto que deben ser verdaderos en esa llamada. Resuelve una vez por ronda, pidiendo todos los modelos, con esos átomos como suposiciones.
- En cada llamada, publica con `on_statistics`:
  - en `step`: `models`, el número de modelos de esta llamada;
  - en `accu`: `models`, la suma de todas las llamadas; `calls`, el número de llamadas; y `per_call`, un array con los modelos de cada llamada en orden.
- Devuelve la pareja `(statistics["user_step"], statistics["user_accu"])` leída tras la última ronda.

```python
>>> step, accu = track_rounds("{a; b; c}.", [["a"], ["a", "b"], []])
>>> step
{'models': 8.0}
>>> accu
{'models': 14.0, 'calls': 3.0, 'per_call': [4.0, 2.0, 8.0]}
```
