# Instrucciones

Vas a escribir en `backend_builder.py` cinco funciones que construyen programas ground con `ctl.backend()`. Las cuatro primeras no usan nada de texto ASP; la quinta mezcla un programa de texto con reglas añadidas por el backend.

Cuando una función devuelva answer sets, usa el formato de siempre: cada modelo es la lista ordenada de los símbolos visibles como cadenas, y la lista de modelos también va ordenada.

## 1. Una regla de elección

Implementa `choose_subsets(names)`.

- `names` son átomos en texto (`"a"`, `"p(1)"`). Conviértelos con `clingo.parse_term`.
- Construye el equivalente de `{ n1; n2; ... }.` y devuelve **todos** sus answer sets.
- Si un nombre se repite, es el mismo átomo.

```python
>>> choose_subsets(["a", "b"])
[[], ['a'], ['a', 'b'], ['b']]
```

## 2. Hacer el grounding tú

Implementa `reachable(edges, start)`.

- `edges` es un iterable de pares de enteros `(u, v)`.
- Representa la alcanzabilidad con átomos `reach(n)`: un hecho para `reach(start)` y, por cada arista `(u, v)`, la regla ground `reach(v) :- reach(u).`
- Devuelve la lista creciente de los nodos `n` con `reach(n)` verdadero.

```python
>>> reachable([(1, 2), (2, 3), (4, 5)], 1)
[1, 2, 3]
```

Fíjate en el test del ciclo `5 → 6 → 5`: los dos átomos se apoyan entre sí, pero nada los funda. Es la semántica de modelos estables trabajando por ti.

## 3. Al menos k

Implementa `at_least(names, k)`.

- Igual que la tarea 1, pero solo los answer sets con al menos `k` átomos verdaderos.
- Usa una regla de peso que defina un átomo **auxiliar sin símbolo** y una restricción sobre él. El auxiliar no debe aparecer en los modelos.

```python
>>> at_least(["a", "b", "c"], 2)
[['a', 'b'], ['a', 'b', 'c'], ['a', 'c'], ['b', 'c']]
```

## 4. Optimizar

Implementa `cheapest(costs, k)`.

- `costs` asocia a cada elemento (en texto) su coste entero.
- Elige al menos `k` elementos minimizando la suma de costes, con `add_minimize`.
- Devuelve `(elegidos, coste)`, con los elegidos ordenados.
- Si no hay ninguna selección posible, lanza `ValueError`.

```python
>>> cheapest({"tren": 30, "bus": 10, "avion": 90, "coche": 25}, 2)
(['bus', 'coche'], 35)
```

## 5. Texto y backend juntos

Implementa `forbid(program, atoms)`.

- Añade `program` como texto y haz el grounding.
- Después, con el backend, añade una restricción por cada átomo de `atoms` que prohíba que sea verdadero.
- Si un átomo de `atoms` no existe en el programa ground, ignóralo.
- Devuelve todos los answer sets.

```python
>>> forbid("{a; b}.", ["a"])
[[], ['b']]
>>> forbid("{a}.", ["zzz"])
[[], ['a']]
```
