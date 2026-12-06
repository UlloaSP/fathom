# Instrucciones

Vas a escribir una heurística de decisión dirigida por una lista de preferencias y a compararla con la heurística de dominio de clasp.

Una **preferencia** es una tupla `(átomo, valor)`:

```python
[("paint(1,b)", True), ("p(2)", False)]
```

significa «si `paint(1,b)` está libre, decide primero hacerlo verdadero; si no, y `p(2)` está libre, decide hacerlo falso».

## 1. `PreferenceHeuristic`

Completa la clase.

- `__init__(preferences)` guarda la lista e inicializa dos contadores, `decisions` y `fallbacks`, a 0.
- `init` traduce cada preferencia a un literal de solver con signo: positivo si el valor es `True`, negativo si es `False`. Usa `clingo.parse_term` para convertir la cadena en `Symbol`. Los átomos que no existan en el programa ground se ignoran.
- `decide` devuelve el **primer literal libre** de la lista, en orden, e incrementa `decisions`. Si no queda ninguno libre, incrementa `fallbacks` y devuelve `0`.

```python
>>> # con {p(1..3)}. y preferencias p(1)=True, p(2)=False, p(3)=True
>>> # primer modelo: p(1) p(3)
```

Nunca devuelvas un literal asignado. Los tests lo vigilan.

## 2. `first_model`

Implementa `first_model(program, preferences)`.

- Usa un `Control(["--models=1"])` con un solo hilo y tu heurística registrada.
- Devuelve el primer modelo como lista ordenada de cadenas (átomos visibles), o `None` si el programa es insatisfacible.

```python
>>> first_model("{p(1..2)}. :- not p(1).", [("p(1)", False), ("p(2)", False)])
['p(1)']
```

La preferencia por `p(1)` falso es imposible y se ignora sola: cuando `decide` se ejecuta, `p(1)` ya no está libre.

## 3. `heuristic_directives`

Implementa `heuristic_directives(preferences)`: devuelve un texto con una directiva `#heuristic` por preferencia, en el mismo orden, de forma que las primeras preferencias se decidan antes.

- Usa el modificador `true` o `false` según el valor.
- Da a cada preferencia un peso mayor que a las que vienen detrás.

```python
>>> print(heuristic_directives([("p(1)", True), ("p(2)", False)]))
#heuristic p(1). [2,true]
#heuristic p(2). [1,false]
```

## 4. `first_model_domain`

Implementa `first_model_domain(program, preferences)`: como `first_model`, pero sin propagador. Añade las directivas de la tarea 3 al programa y usa `--heuristic=Domain`.

Los tests comprueban que, para las mismas preferencias, las dos funciones devuelven el mismo primer modelo.
