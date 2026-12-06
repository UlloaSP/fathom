# Instrucciones

Vas a implementar la restricción **all-different** sobre átomos `name(Item, Value)`: dos ítems no pueden tomar el mismo valor. Primero la harás correcta (detectar conflictos y deshacer estado), luego eficiente (deducir) y al final medirás la diferencia.

El programa típico sobre el que trabajarás:

```asp
item(1..4). value(1..4).
1 { assign(I,V) : value(V) } 1 :- item(I).
#show assign/2.
```

Sin propagador, este programa tiene 4⁴ = 256 modelos. Con tu all-different, solo las 24 permutaciones.

## 1. Detectar conflictos y deshacer

Completa `AllDifferent(name, propagate_values=True)`. En esta tarea basta con el comportamiento de `propagate_values=False`.

- En `init`, recorre los átomos `name/2`. Para cada literal de solver, guarda qué valores (el segundo argumento, como `Symbol`) representa; para cada valor, guarda sus literales. Vigila cada literal.
- Crea el estado: `self.state = [{} for _ in range(init.number_of_threads)]`. Cada diccionario mapea `valor → literal que lo ocupa` en ese hilo. Los tests leen este atributo con este formato exacto.
- En `propagate`, para cada literal de `changes` y cada valor suyo: si el valor ya está ocupado por **otro** literal, añade el nogood `[ocupante, lit]` y, si te dice que pares, retorna. Si no, ocupa el valor.
- En `undo`, libera los valores que ocupaban los literales de `changes`, y solo si siguen ocupados por ellos.

Casos que los tests comprueban:

- tras cada `propagate`, todo valor del estado está ocupado por un literal verdadero en ese momento;
- con 2 y 4 hilos, los modelos siguen siendo exactamente las permutaciones;
- dos hechos con el mismo valor hacen el programa insatisfacible.

## 2. Deducir

Cuando `propagate_values` es `True`, al ocupar un valor añade además una cláusula `[-lit, -otro]` por cada otro literal de ese valor que no sea ya falso, y llama a `control.propagate()`.

Los tests comprueban que, al terminar tu `propagate`, cualquier otro literal de un valor recién ocupado ya es falso.

## 3. Resolver

Implementa `solve_all_different(program, name, threads=1)`: enumera todos los answer sets con tu propagador (con `--parallel-mode` si `threads > 1`) y devuélvelos como listas ordenadas de cadenas, en una lista ordenada.

```python
>>> solve_all_different("1 { color(N,C) : c(C) } 1 :- n(N). n(a;b). c(red;green). #show color/2.", "color")
[['color(a,green)', 'color(b,red)'], ['color(a,red)', 'color(b,green)']]
```

## 4. Medir

Implementa `conflicts(program, propagator)`: enumera todos los modelos de `program` con `propagator` registrado en un único hilo y devuelve, como `int`, el número de conflictos que contó clasp.

El test compara tu all-different con un propagador que solo usa `check`, y exige que el tuyo necesite menos de un tercio de sus conflictos.
