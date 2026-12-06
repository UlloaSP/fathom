# Instrucciones

Vas a trabajar con programas divididos en partes. En todas las tareas, un answer set se representa como en `hello-control`: la lista ordenada de los símbolos visibles convertidos con `str`.

## 1. Instanciar partes con argumentos

Implementa `ground_parts(program, parts)`.

- `parts` es una lista de pares `(nombre, argumentos)`. Cada argumento es un `int` de Python, que debe llegar a clingo como número, o un `str`, que debe llegar como **constante simbólica** (no como cadena entre comillas).
- Instancia todas las partes en una sola llamada a `ground` y devuelve **todos** los answer sets, ordenados.

```python
>>> ground_parts("#program pair(x, y). r(x, y).", [("pair", ["lunes", 7])])
[['r(lunes,7)']]
>>> ground_parts("a. #program step(t). p(t).", [("base", []), ("step", [1]), ("step", [2])])
[['a', 'p(1)', 'p(2)']]
```

## 2. Paso a paso

Implementa `steps_until(program, n)`.

- Usa **un solo** `Control`. Instancia `base` y resuelve; luego `step(1)` y resuelve; y así hasta `step(n)`.
- Devuelve una lista con `n + 1` elementos: el answer set obtenido tras cada paso, o `None` si en ese paso no hay ninguno.
- Los programas de esta tarea tienen como mucho un answer set por paso.

```python
>>> steps_until("c(0). #program step(t). c(t) :- c(t-1).", 2)
[['c(0)'], ['c(0)', 'c(1)'], ['c(0)', 'c(1)', 'c(2)']]
```

## 3. Un Control que no se repite

Implementa la clase `StepGrounder`.

- `StepGrounder(program)` crea un `Control` que enumera todos los modelos y le añade el programa.
- `ground(name, *args)` instancia la parte `(name, args)` si no se ha instanciado antes con **esos mismos argumentos**, y devuelve `True`. Si ya se instanció, no hace nada y devuelve `False`. Los argumentos siguen las reglas de la tarea 1, así que `1` y `"a"` son argumentos distintos.
- `solve()` devuelve todos los answer sets del programa instanciado hasta ese momento, ordenados.

```python
>>> g = StepGrounder("#program step(t). { p(t) }.")
>>> g.ground("step", 1)
True
>>> g.solve()
[[], ['p(1)']]
>>> g.ground("step", 1)        # con un Control desnudo, aquí saltaría "redefinition of atom"
False
```

## 4. Qué deja la limpieza

Implementa `next_step_domain(program, next_part, cleanup)`.

- Crea un `Control` y ajusta su limpieza automática según `cleanup`.
- Instancia `base`, resuelve, e instancia la parte `next_part` (sin parámetros).
- Devuelve la lista ordenada, como cadenas, de todos los átomos que hay en `ctl.symbolic_atoms` en ese momento.

```python
>>> prog = "{ p(1..3) }. :- p(2). #program next. r(X) :- p(X)."
>>> next_step_domain(prog, "next", cleanup=True)
['p(1)', 'p(3)', 'r(1)', 'r(3)']
>>> next_step_domain(prog, "next", cleanup=False)
['p(1)', 'p(2)', 'p(3)', 'r(1)', 'r(2)', 'r(3)']
```
