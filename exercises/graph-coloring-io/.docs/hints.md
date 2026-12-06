# Pistas

## General

- Escribe dos funciones auxiliares, `to_symbol` y `from_symbol`, y úsalas en todas las tareas. Si la ida y la vuelta son inversas exactas, la mitad de los tests se resuelven solos.
- Un `bool` es un `int` en Python. Aquí no aparecen, pero no está de más rechazarlos.

## 1. Del grafo a los hechos

- Recorre `graph.items()` y añade cada vecino también al conjunto de nodos.
- Un `dict` usado como conjunto ordenado (`nodes.setdefault(n)`) evita duplicados sin perder el orden, aunque un `set` también sirve.
- El texto de cada hecho es `str(Function(nombre, [simbolos...])) + "."`.

## 2. Todos los coloreados

- Añade `ENCODING` y los hechos al mismo `Control`, con dos llamadas a `add` si quieres.
- Dentro de `on_model`, filtra con `atom.match("assign", 2)` y desempaqueta `atom.arguments`.
- El diccionario de cada modelo se construye **dentro** del callback.

## 3. Completar un coloreado parcial

- Genera hechos `fixed(N,C)` con los mismos símbolos que el resto.
- Añade la restricción `:- fixed(N,C), not assign(N,C).`
- Con un solo modelo basta: pide `limit=1`.
- Para validar, calcula el conjunto de nodos igual que en la tarea 1.

## 4. El número cromático

- Prueba `k` desde `0` hasta el número de nodos, con `range(1, k + 1)` como paleta.
- Para saber si `k` funciona basta con un modelo: `colorings(graph, colores, limit=1)`.
- Si el bucle termina sin éxito, devuelve `None`.
