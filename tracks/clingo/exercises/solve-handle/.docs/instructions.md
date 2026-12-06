# Instrucciones

Vas a escribir cinco funciones en `solve_handle.py`. Todas devuelven los modelos como listas ordenadas de cadenas con los símbolos visibles. Lo que cambia de una a otra es **quién controla la búsqueda y cuándo se detiene**.

Varios tests usan programas con una cantidad astronómica de modelos o que clasp tarda horas en resolver. Si una función no se detiene cuando debe, el test no fallará: se quedará colgado. Ese también es un resultado.

## 1. Los primeros n

Implementa `first_n_models(program, n)`.

- Devuelve los primeros `n` modelos que encuentre clingo, o todos si hay menos.
- No debe calcular ni un modelo más de los necesarios: usa `yield_=True` y para en cuanto tengas suficientes.
- Con `n <= 0`, devuelve `[]`.

```python
>>> len(first_n_models("{ a(1..40) }.", 3))
3
```

## 2. Busca hasta encontrar

Implementa `find_first(program, predicate)`.

- `predicate` recibe la lista ordenada de cadenas de cada modelo y devuelve `True` o `False`.
- Enumera los modelos y detente en el primero que cumpla el predicado. Hazlo desde `on_model`, sin handle.
- Devuelve una tupla `(modelo, exhausted)`: el modelo encontrado (o `None`) y el `exhausted` del `SolveResult`.

```python
>>> find_first("1 { p(1..5) } 1.", lambda atoms: "p(4)" in atoms)
(['p(4)'], False)
>>> find_first("1 { p(1..5) } 1.", lambda atoms: "p(9)" in atoms)
(None, True)
```

## 3. Con límite de tiempo

Implementa `solve_with_timeout(program, seconds)`.

- Busca **un** modelo en segundo plano (`async_=True`).
- Si no hay resultado en `seconds` segundos, cancela la búsqueda.
- Devuelve `"SAT"`, `"UNSAT"` o `"UNKNOWN"` según el `SolveResult` final.

## 4. Un generador perezoso

Implementa `iter_models(program)` como **generador** de Python (con `yield`).

- Cada elemento es un modelo, como lista ordenada de cadenas.
- Cada modelo se calcula solo cuando quien llama pide el siguiente.
- Si quien llama abandona el generador a medias con `close()`, el handle debe cerrarse limpiamente.

```python
>>> gen = iter_models("{ a(1..40) }.")
>>> next(gen)        # el primero que encuentre clasp; con 5.8 suele ser []
[]
>>> gen.close()      # los otros 2^40 - 1 modelos nunca se calculan
```

## 5. Interrupción desde otro hilo

Implementa `interrupt_after(program, seconds)`.

- Llama a `solve` de forma **bloqueante**, buscando un modelo.
- Antes, programa un `threading.Timer` que llame a `ctl.interrupt()` pasados `seconds` segundos.
- Si la búsqueda termina antes, cancela el temporizador: no debe quedar ningún hilo vivo ni ninguna interrupción pendiente.
- Devuelve `{"result": "SAT" | "UNSAT" | "UNKNOWN", "interrupted": bool}`.
