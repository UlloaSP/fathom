# Instrucciones

Vas a escribir un propagador que impone la restricción «como mucho K átomos de una firma pueden ser verdaderos», sin escribirla en ASP. Empezarás por observar cómo se traducen los átomos a literales de solver, porque de esa traducción depende que tu propagador cuente bien.

## 1. El mapa de literales

Implementa `solver_literals(program, name, arity)`.

- Crea un `Control`, registra un propagador auxiliar (puedes definir la clase que quieras), añade el programa, haz el grounding y llama a `solve`.
- En el `init` de ese propagador, recorre los átomos de la firma `name/arity` y guarda `str(símbolo) → literal de solver`.
- Devuelve el diccionario.

```python
>>> lits = solver_literals("{p(1)}. p(2) :- p(1). {p(3)}.", "p", 1)
>>> lits["p(1)"] == lits["p(2)"]
True
>>> lits["p(1)"] == lits["p(3)"]
False
```

Los números concretos dependen del grounder y del preprocesado. Los tests solo comprueban qué átomos comparten literal.

## 2. El propagador `AtMostK`

Completa la clase `AtMostK(name, arity, k, mode=None)`.

- En `init`, recorre los átomos `name/arity` y guarda, para cada literal de solver, **cuántos átomos** lo comparten. Congela esos literales.
- Si `mode` no es `None`, asígnalo a `init.check_mode`.
- En `check`, suma los átomos verdaderos. Si la suma supera `k`, añade una cláusula que prohíba la combinación de literales verdaderos responsable y retorna.
- Respeta la regla de oro: si `add_clause` devuelve `False`, retorna en el acto.

```python
>>> ctl = clingo.Control(["0"])
>>> ctl.register_propagator(AtMostK("p", 1, 1))
>>> ctl.add("{p(1..3)}.")
>>> ctl.ground()
>>> # modelos: {}, {p(1)}, {p(2)}, {p(3)}
```

Ojo con dos casos que los tests cubren:

- Átomos equivalentes: en `{p(1)}. p(2) :- p(1).`, hacer verdadero `p(1)` pone **dos** átomos `p` en el modelo.
- Hechos: todos comparten el literal siempre verdadero. Si hay más de `k` hechos de la firma, el programa no tiene modelos.

## 3. Modos de comprobación

Añade a `AtMostK` dos contadores, `total_checks` y `partial_checks`, que empiecen en 0 y que `check` incremente según `control.assignment.is_total`.

Los tests usarán esos contadores para confirmar que:

- con el modo por defecto, `check` solo ve asignaciones totales;
- con `PropagatorCheckMode.Fixpoint` y `Both`, también ve asignaciones parciales;
- los modelos son los mismos con cualquier modo.

Si tu `check` de la tarea 2 solo mira literales verdaderos, no tendrás que cambiar nada más.

## 4. Todo junto

Implementa `solve_at_most(program, name, arity, k, threads=1)`.

- Enumera **todos** los answer sets de `program` con un `AtMostK` registrado.
- Si `threads > 1`, añade `--parallel-mode=<threads>` a los argumentos del `Control`.
- Devuelve los modelos con los átomos visibles como cadenas, ordenados por dentro y por fuera.

```python
>>> solve_at_most("{p(1..3)}. q(X) :- p(X). #show q/1.", "p", 1, 1)
[[], ['q(1)'], ['q(2)'], ['q(3)']]
```
