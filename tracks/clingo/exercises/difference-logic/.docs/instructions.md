# Instrucciones

Vas a construir un pequeño solver de lógica de diferencias sobre clingo: leer los átomos `&diff`, detectar inconsistencias con Bellman-Ford, rechazarlas desde un propagador y devolver los valores de las variables junto a cada modelo.

La gramática `THEORY` ya está en la plantilla. Añádela a cada `Control` antes del programa.

## 1. Leer un átomo

Implementa `parse_diff(atom)`: recibe un `TheoryAtom` de la forma `&diff{ x - y } <= c` y devuelve `(str(x), str(y), c)`, con `c` como `int`.

- `c` puede llegar como número o como `-` unario aplicado a un número.
- Si el átomo no tiene exactamente un elemento con un único término `x - y`, o el operador no es `<=`, lanza `ValueError`.

```python
>>> parse_diff(atomo_de("&diff{ start(t1) - start(t2) } <= -3."))
('start(t1)', 'start(t2)', -3)
```

## 2. Buscar ciclos negativos

Implementa `negative_cycle(edges)`. Cada arista es `(u, v, w, tag)` y significa `d(v) <= d(u) + w`. `tag` es una etiqueta opaca (en el propagador será un literal).

- Usa Bellman-Ford con todas las distancias iniciales a 0 (fuente virtual).
- Si no hay ciclo negativo, devuelve `(None, dist)`, donde `dist` asigna una distancia a cada nodo que aparezca en alguna arista y cumple `dist[v] <= dist[u] + w` para todas.
- Si lo hay, devuelve `(etiquetas, cualquier_cosa)`, donde `etiquetas` son las de las aristas de **un** ciclo negativo, sin aristas ajenas.

```python
>>> negative_cycle([("a", "b", 1, "x"), ("b", "a", -2, "y")])[0]
['y', 'x']        # el orden no importa
```

## 3. El propagador

Completa `DifferenceLogic`.

- En `init`, recorre `init.theory_atoms`, quédate con los de nombre `diff`, conviértelos con `parse_diff` y guarda una arista `(y, x, c, literal_de_solver)` por cada `x - y <= c`. Vigila cada literal. Prepara `self.values` con una entrada por hilo.
- En `check`, toma las aristas cuyo literal es verdadero y busca un ciclo negativo. Si lo hay, añade la cláusula que prohíbe activar todas sus aristas a la vez y retorna. Si no, guarda en `self.values[control.thread_id]` un diccionario `{variable: valor}` con **todas** las variables de los átomos `&diff` (activos o no), desplazado para que el mínimo sea 0.

## 4. Resolver

Implementa `solve_dl(program, threads=1)`.

- Enumera todos los answer sets de `THEORY + program` con tu propagador.
- Para cada modelo, devuelve `(átomos visibles ordenados, valores)`, leyendo los valores del hilo que encontró el modelo.
- Ordena la lista resultante por los átomos.

```python
>>> solve_dl("&diff{ b - a } <= 5. &diff{ a - b } <= -2.")
[([], {'a': 0, 'b': 2})]
```
