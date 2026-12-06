# Instrucciones

Vas a escribir cuatro funciones que inspeccionan la tabla de átomos de un programa. Todas instancian la parte `base` del programa que reciben. En todas, los átomos se representan como cadenas con `str(símbolo)`.

## 1. La tabla completa

Implementa `atom_table(program)`.

- Devuelve una lista ordenada de pares `(átomo, tipo)` con **todos** los átomos de la tabla.
- El tipo es `"fact"` si el átomo es un hecho, `"external"` si es un externo y `"rule"` en cualquier otro caso.

```python
>>> atom_table("p(1..2). { q(X) } :- p(X). #external e.")
[('e', 'external'), ('p(1)', 'fact'), ('p(2)', 'fact'), ('q(1)', 'rule'), ('q(2)', 'rule')]
>>> atom_table("{ a }. b :- a. c :- d.")
[('a', 'rule'), ('b', 'rule')]
```

## 2. Firmas vacías

Implementa `empty_signatures(program)`.

- Devuelve, ordenadas, las firmas de `signatures` que no tienen **ningún** átomo en la tabla.
- Formato `"nombre/aridad"`. Si la firma es de negación clásica, añade un `-` delante: `"-p/1"`.

```python
>>> empty_signatures("p(1..3). s(X) :- p(X), X > 5. u :- v. ok.")
['s/1', 'u/0', 'v/0']
>>> empty_signatures("p(1). q :- -p(2).")
['-p/1', 'q/0']
```

## 3. Literales

Implementa `literals(program, atoms)`.

- `atoms` es un iterable de átomos como texto.
- Devuelve un diccionario que asocia cada uno con su literal en el solver, o con `None` si no está en la tabla.

```python
>>> literals("{ a; b }. #external e.", ["a", "e", "zzz"])
{'a': 2, 'e': 1, 'zzz': None}          # los números concretos pueden variar
```

## 4. Lo que aprende el solver

Implementa `facts_before_after(program)`.

- Devuelve un par de listas ordenadas: los hechos de la tabla justo después del grounding, y los hechos después de resolver y limpiar.
- Llama tú a `cleanup()` después de `solve()`.

```python
>>> facts_before_after("{ a }. b :- a. :- not a.")
([], ['a', 'b'])
>>> facts_before_after("{ a }. b :- a. b :- not a.")
([], [])
```
