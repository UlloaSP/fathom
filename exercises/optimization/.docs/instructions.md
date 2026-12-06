# Instrucciones

Vas a escribir cinco funciones en `optimization.py`. Las cuatro primeras reciben un programa que ya trae sus sentencias de optimización; la última construye el programa ella misma. Los átomos se devuelven, como siempre, en listas ordenadas de cadenas con los símbolos visibles.

## 1. El óptimo

Implementa `optimum(program)`.

- Devuelve un `dict` con:
  - `"cost"`: el coste del mejor modelo encontrado, como lista de enteros;
  - `"atoms"`: sus átomos visibles;
  - `"proven"`: si la búsqueda llegó a demostrar que es óptimo.
- Un programa sin sentencias de optimización devuelve su primer modelo con `"cost": []`.
- Un programa insatisfacible devuelve `None`.

```python
>>> optimum("{a; b}. :- not a, not b. #minimize { 2,a : a; 1,b : b }.")
{'cost': [1], 'atoms': ['b'], 'proven': True}
```

## 2. Todos los óptimos

Implementa `all_optimal(program)`.

- Devuelve **todos** los modelos óptimos, sin repeticiones, ordenados.
- Usa el modo de optimización adecuado de clasp; no compares costes a mano.

## 3. La traza de la búsqueda

Implementa `cost_trace(program)`.

- Devuelve el coste de cada modelo que reporta clingo en el modo por defecto, en el orden en que llegan.
- No ordenes nada: el orden es justamente lo interesante.
- Un programa sin optimización tiene una traza de un solo elemento: `[[]]`.

## 4. Bajo una cota

Implementa `models_within(program, bound)`.

- `bound` es una lista de enteros, uno por prioridad, de mayor a menor.
- Devuelve todos los modelos cuyo coste es menor o igual que `bound` (en orden lexicográfico), ordenados.

```python
>>> models_within("{a; b}. #minimize { 1,a : a; 1,b : b }.", [1])
[[], ['a'], ['b']]
```

## 5. La mochila

Implementa `knapsack(items, capacity)`.

- `items` es un diccionario `{nombre: (peso, valor)}`. Los nombres pueden contener espacios y comillas.
- Elige los objetos de mayor valor total cuyo peso total no supere `capacity`.
- Devuelve `(valor_total, nombres_elegidos)`, con los nombres ordenados.
- Cuidado con los objetos que comparten valor: todos deben sumar.

```python
>>> knapsack({"a": (1, 5), "b": (1, 5), "c": (1, 5)}, 3)
(15, ['a', 'b', 'c'])
```

Todos los tests de esta tarea tienen un único óptimo.
