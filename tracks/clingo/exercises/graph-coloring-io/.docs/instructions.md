# Instrucciones

Vas a envolver la codificación de coloreado `ENCODING` en cuatro funciones de `graph_coloring_io.py`. Los grafos llegan como diccionarios de listas de adyacencia, y los nodos y colores pueden ser enteros, cadenas o tuplas de esos tipos.

```python
TRIANGLE = {"a": ["b", "c"], "b": ["c"]}
```

## 1. Del grafo a los hechos

Implementa `graph_facts(graph, colors)`. Devuelve el texto de un programa con:

- `node(N).` para cada nodo, tanto si es clave del diccionario como si solo aparece como vecino;
- `edge(U,V).` para cada vecino `V` de la lista de `U`;
- `color(C).` para cada color de la paleta.

Los enteros se convierten en números, las cadenas en cadenas de ASP y las tuplas en tuplas. Ningún nombre de nodo, por raro que sea, debe poder añadir hechos que no correspondan al grafo.

```python
>>> print(graph_facts({"x": ["y"]}, [1]))
node("x").
node("y").
edge("x","y").
color(1).
```

El orden de las líneas no importa: los tests comprueban los átomos, no el texto.

## 2. Todos los coloreados

Implementa `colorings(graph, colors, limit=0)`.

- Resuelve `ENCODING` junto con los hechos de la tarea 1, pidiendo como mucho `limit` modelos (`0` = todos).
- Devuelve una lista con un diccionario por modelo, que asocia cada nodo con su color.
- Las claves y los valores deben ser **exactamente** los valores de Python que entraron: el nodo `1` y el nodo `"1"` son distintos.

```python
>>> colorings({1: [2], 2: [3], 3: [4], 4: [1]}, [0, 1])
[{1: 0, 2: 1, 3: 0, 4: 1}, {1: 1, 2: 0, 3: 1, 4: 0}]     # en cualquier orden
>>> colorings({"a": ["b", "c"], "b": ["c"]}, ["r", "g"])
[]
>>> colorings({}, ["r"])
[{}]
```

## 3. Completar un coloreado parcial

Implementa `extend_coloring(graph, colors, partial)`.

- `partial` es un diccionario nodo → color con algunos nodos ya decididos.
- Devuelve un coloreado completo que respete `partial`, o `None` si no existe.
- Si `partial` menciona un nodo que no está en el grafo o un color que no está en la paleta, lanza `ValueError` antes de resolver.

```python
>>> extend_coloring({1: [2], 2: [3], 3: [4], 4: [1]}, ["r", "g"], {1: "g"})
{1: 'g', 2: 'r', 3: 'g', 4: 'r'}
>>> extend_coloring({1: [2], 2: [3], 3: [4], 4: [1]}, ["r", "g"], {1: "g", 2: "g"})
None
```

## 4. El número cromático

Implementa `chromatic_number(graph)`.

- Devuelve el menor `k` tal que el grafo se puede colorear con los colores `1..k`.
- El grafo vacío necesita `0` colores.
- Si ningún `k` funciona (el grafo tiene un bucle), devuelve `None`.

```python
>>> chromatic_number({})
0
>>> chromatic_number({"a": ["b", "c"], "b": ["c"]})
3
>>> chromatic_number({"a": ["a"]})
None
```
