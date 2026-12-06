# Instrucciones

Vas a escribir cinco funciones en `solve_control.py`. Salvo en la tarea 2, todo el trabajo se hace añadiendo cláusulas o nogoods desde `on_model` a través de `model.context`. No uses `--project` ni `--enum-mode` donde la tarea diga «a mano».

Varios tests usan programas con miles de millones de answer sets. Si tu función los enumera todos en lugar de podar, el test no fallará: se quedará colgado.

## 1. Proyección a mano

Implementa `project_by_hand(program, name, arity)`.

- Devuelve las combinaciones distintas de átomos `name/arity` que aparecen en los answer sets, cada una como lista ordenada de cadenas. La lista exterior también va ordenada.
- Tras cada modelo, añade una cláusula que obligue a los siguientes a cambiar al menos uno de esos átomos.
- Si no hay ningún átomo con esa firma, la única proyección es `[]` (siempre que el programa sea satisfacible).

```python
>>> project_by_hand("{ p(1..2) }. { q(1..30) }.", "p", 1)
[[], ['p(1)'], ['p(1)', 'p(2)'], ['p(2)']]
```

## 2. Proyección de clasp

Implementa `project_builtin(program, name, arity)`.

- Mismo resultado que la tarea 1, pero sin cláusulas: usa `--project` y `Control.add_project`.

## 3. Modelos mínimos

Implementa `minimal_models(program, name, arity)`.

- Devuelve las proyecciones sobre `name/arity` que son **mínimas respecto a la inclusión**: no existe otra proyección que sea subconjunto estricto suyo.
- Tras cada modelo, añade un nogood que prohíba los superconjuntos de su proyección.
- Ordena el resultado como en la tarea 1.

```python
>>> minimal_models("1 { p(1..3) }. { q(1..25) }.", "p", 1)
[['p(1)'], ['p(2)'], ['p(3)']]
```

## 4. Consecuencias valientes a mano

Implementa `brave_by_hand(program)`.

- Devuelve la lista ordenada de **todos los átomos** (no solo los visibles) que son verdaderos en algún answer set.
- Tras cada modelo, exige con una cláusula que el siguiente aporte algún átomo que todavía no hayas visto. Para cuando ya no quede ninguno.
- Devuelve `None` si el programa no tiene answer sets.

## 5. Consecuencias prudentes a mano

Implementa `cautious_by_hand(program)`.

- Devuelve la lista ordenada de todos los átomos que son verdaderos en **todos** los answer sets.
- Tras cada modelo, quédate con la intersección y exige que el siguiente modelo haga falso al menos uno de los candidatos. Para cuando no quede ninguno.
- Devuelve `None` si el programa no tiene answer sets.

```python
>>> cautious_by_hand("{ q(1..40) }. f. g :- f.")
['f', 'g']
```
