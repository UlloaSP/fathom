# Instrucciones

Vas a escribir el bucle incremental y a usarlo para guiar a un robot. Todos los programas de este ejercicio siguen el esquema de la introducción: partes `base`, `step(t)` y `check(t)`, con un externo `query(t)` en `check(t)`.

## 1. Las partes de cada paso

Implementa `parts_for_step(t)`.

- En el paso 0 hay que instanciar `base` y `check(0)`.
- En cualquier paso `t > 0` hay que instanciar `step(t)` y `check(t)`.
- Devuelve la lista de pares `(nombre, argumentos)` lista para pasársela a `ground`. Los argumentos son `Symbol`.

```python
>>> parts_for_step(0)
[('base', []), ('check', [Number(0)])]
>>> parts_for_step(4)
[('step', [Number(4)]), ('check', [Number(4)])]
```

## 2. El bucle

Implementa `solve_incremental(program, max_horizon)`, de momento sin preocuparte de `min_horizon`.

- Usa **un único** `Control` y añade `program` una sola vez.
- Para cada `t` desde 0 hasta `max_horizon`: instancia las partes del paso `t`, haz verdadero `query(t)` y resuelve.
- Si hay modelo, devuelve `Plan(t, atoms)`, donde `atoms` es la lista ordenada de símbolos visibles del modelo, como cadenas.
- Si no lo hay, desactiva `query(t)` antes de pasar al siguiente paso.
- Si se agota el límite sin solución, devuelve `None`.
- Cada parte se instancia **una sola vez** y se hace un único `solve` por horizonte probado. Los tests lo comprueban espiando el `Control`.

```python
>>> solve_incremental(COUNTER, 10)        # COUNTER está en los tests
Plan(horizon=3, atoms=['inc(1)', 'inc(2)', 'inc(3)'])
>>> solve_incremental(COUNTER, 2)
None
```

## 3. El robot

Implementa `robot_plan(width, height, walls, start, goal, max_horizon)`.

- La codificación ya está escrita en `ROBOT_ENCODING`. Tú construyes los hechos de la instancia (`size/2`, `start/2`, `goal/2`, `wall/2`), los añades a la parte `base` y llamas a `solve_incremental`.
- Las casillas son pares `(x, y)` con `0 ≤ x < width` y `0 ≤ y < height`. `walls` es un iterable de casillas bloqueadas.
- Devuelve la lista de movimientos (`"up"`, `"down"`, `"left"`, `"right"`) **ordenada por instante**, o `None` si no hay plan dentro del límite.

```python
>>> robot_plan(3, 1, [], (0, 0), (2, 0), 10)
['right', 'right']
>>> robot_plan(3, 3, {(1, 0), (1, 1)}, (0, 0), (2, 0), 10)
['up', 'up', 'right', 'right', 'down', 'down']
```

## 4. Un horizonte mínimo

Añade a `solve_incremental` el parámetro `min_horizon` (por defecto 0).

- Los horizontes menores que `min_horizon` no se resuelven: sus partes se instancian todas juntas en **una sola** llamada a `ground`, sin ningún `solve`.
- A partir de `min_horizon`, el bucle sigue como en la tarea 2.
- Si `min_horizon > max_horizon`, devuelve `None`.

```python
>>> plan = solve_incremental(COUNTER, 10, min_horizon=5)
>>> plan.horizon
5
```
