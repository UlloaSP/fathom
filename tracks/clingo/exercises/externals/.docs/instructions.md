# Instrucciones

Vas a manejar externos desde Python. En todas las tareas, los átomos llegan como texto (`"rain"`, `"q(2)"`) y los answer sets se devuelven como en los ejercicios anteriores: listas ordenadas de símbolos visibles, dentro de una lista ordenada.

## 1. Escenarios

Implementa `scenario_models(program, scenarios)`.

- Crea **un** `Control` que enumere todos los modelos, añade el programa e instancia `base` una sola vez.
- `scenarios` es una lista de diccionarios `{átomo: valor}`, donde el valor es `True`, `False` o `None` (libre).
- Para cada escenario, aplica sus asignaciones en orden y resuelve. Devuelve la lista con los answer sets de cada escenario.
- Las asignaciones **se acumulan**: un escenario parte del estado que dejó el anterior.
- Asignar un valor a algo que no es externo no debe romper nada.

```python
>>> program = "#external rain. #external sun. wet :- rain. warm :- sun."
>>> scenario_models(program, [{"rain": True}, {"sun": True}, {"rain": False}])
[[['rain', 'wet']], [['rain', 'sun', 'warm', 'wet']], [['sun', 'warm']]]
```

## 2. Liberar

Amplía `scenario_models` para que acepte un cuarto valor: la cadena `"release"`, que libera el externo.

- Después de liberar un átomo, asignarle un valor no tiene efecto.
- Cualquier otro valor que no sea `True`, `False`, `None` o `"release"` lanza `ValueError`. No se lo pases a clingo: comprueba la introducción para ver por qué sería peligroso.

```python
>>> scenario_models(program, [{"rain": True}, {"rain": "release"}, {"rain": True}])
[[['rain', 'wet']], [[]], [[]]]
```

## 3. Por literal

Implementa `literal_models(program, atom, negate)`.

- Instancia `base`, busca el átomo `atom` en `ctl.symbolic_atoms` y obtén su literal entero.
- Si el átomo no está instanciado o no es externo, lanza `KeyError`.
- Asigna `True` al literal o, si `negate` es verdadero, a su negación (`-literal`). Usa el literal, no el símbolo.
- Devuelve todos los answer sets.

```python
>>> literal_models("#external rain. [true] wet :- rain.", "rain", negate=True)
[[]]
```

## 4. El panel de control

Implementa la clase `Switchboard`.

- `Switchboard(program)` crea el `Control`, añade el programa e instancia `base`.
- `externals()` devuelve la lista ordenada de los átomos que **ahora mismo** son externos.
- `set(atom, value)` acepta los mismos valores que la tarea 2. Si `atom` no es externo, no hace nada y devuelve `False`. Si lo es, aplica el valor y devuelve `True`.
- `add_part(name, *args)` instancia la parte `name` con argumentos enteros.
- `models()` devuelve todos los answer sets.

```python
>>> sb = Switchboard("#external light(1..2). on(X) :- light(X). #program fix(x). light(x).")
>>> sb.externals()
['light(1)', 'light(2)']
>>> sb.add_part("fix", 1)
>>> sb.externals()
['light(2)']
>>> sb.set("light(1)", False)
False
>>> sb.models()
[['light(1)', 'on(1)']]
```
