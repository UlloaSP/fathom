# Instrucciones

Vas a escribir en `ground_observer.py` varios observadores y las funciones que los usan. Cada función recibe un programa de texto, crea un `Control`, registra su observador, hace el grounding y devuelve lo que el observador haya recogido. Solo la tarea 4 resuelve.

## 1. Contar sentencias

Implementa `count_rules(program)`.

Devuelve un diccionario con estas ocho claves, todas presentes aunque valgan 0:

| clave | qué cuenta |
|---|---|
| `choice` | llamadas a `rule` con `choice=True` |
| `constraint` | `rule` sin elección y con cabeza vacía |
| `disjunctive` | `rule` sin elección y con más de un átomo en la cabeza |
| `fact` | `rule` sin elección, un átomo en la cabeza y cuerpo vacío |
| `normal` | el resto de llamadas a `rule` |
| `weight` | llamadas a `weight_rule` |
| `minimize` | llamadas a `minimize` |
| `external` | llamadas a `external` |

Aplica los criterios en ese orden: una regla de elección con cabeza vacía cuenta como `choice`.

```python
>>> count_rules("p(1..2). {q(X)} :- p(X). r :- q(1), not q(2). :- q(1), q(2). a | b.")
{'fact': 2, 'normal': 1, 'constraint': 1, 'disjunctive': 1, 'choice': 2,
 'weight': 0, 'minimize': 0, 'external': 0}
```

## 2. La tabla de salida

Implementa `output_table(program)`.

- Devuelve `(nombres, hechos)`.
- `nombres` asocia cada número de átomo distinto de 0 con su símbolo visible, como cadena.
- `hechos` es la lista ordenada de los símbolos visibles que llegan con átomo 0.

```python
>>> output_table("p(1..2). {r}. s :- r.")
({1: 'r', 2: 's'}, ['p(1)', 'p(2)'])
```

Los números concretos pueden variar; los tests solo comprueban qué símbolos aparecen y dónde.

## 3. Un `--text` casero

Implementa `ground_text(program)`.

Devuelve las sentencias del programa ground como líneas de texto, **sin repetir y ordenadas** alfabéticamente.

**Nombres.** Un átomo se escribe con su símbolo. El símbolo sale de `output_atom` o, si no aparece ahí, de `ctl.symbolic_atoms` (buscando por `literal`). Si no está en ninguno de los dos, es un auxiliar y se escribe `#N`, con su número. Un literal negativo se escribe `not ` seguido del átomo.

**Hechos visibles.** Cada `output_atom` con átomo 0 produce la línea `símbolo.`

**Reglas.** Los literales del cuerpo se ordenan alfabéticamente y se separan con `, `. Los átomos de la cabeza también se ordenan.

| sentencia | formato |
|---|---|
| hecho | `a.` |
| normal | `h :- b1, not b2.` |
| restricción | `:- b1, b2.` |
| disyuntiva | las cabezas unidas por una barra vertical con un espacio a cada lado (ver debajo) |
| elección | `{a; b}.` o `{a; b} :- c.` |
| de peso | la cabeza como arriba y el cuerpo `L { lit=peso; lit=peso }`, con los elementos ordenados: `h :- 2 { a=1; not b=1 }.` |
| minimize | `#minimize { peso@prioridad: lit; ... }.` con los elementos ordenados |
| externo | `#external a.` |

Una regla disyuntiva se escribe así:

```text
e | f :- b.
```

```python
>>> ground_text("a. {b}. c :- b, not d. {d}. :- c, d. e | f :- b.")
[':- c, d.', 'a.', 'c :- b, not d.', 'e | f :- b.', '{b}.', '{d}.']
```

## 4. Reglas por paso

Implementa `rules_by_step(program, steps)`.

- `program` tiene una parte `base` y, opcionalmente, una parte `#program step(k).`
- Haz el grounding de `base` y resuelve. Después, para cada `k` de 1 a `steps`, haz el grounding de `step(k)` y resuelve.
- Devuelve una lista con el número de reglas (llamadas a `rule` más llamadas a `weight_rule`) que llegaron en cada paso: el primer elemento corresponde a `base`.

```python
>>> rules_by_step("{a}.\n#program step(k).\nq(k) :- a.\n{r(k)}.", 3)
[1, 2, 2, 2]
```
