# Pistas

## General

- `decide` debe devolver un literal libre o `0`. Comprueba siempre `assignment.is_free(lit)`.
- Un hilo y `--models=1` hacen que el primer modelo sea reproducible.

## 1. `PreferenceHeuristic`

- `init.symbolic_atoms[clingo.parse_term("p(1)")]` devuelve el átomo o `None`.
- `lit = init.solver_literal(atom.literal)`; guarda `lit` o `-lit` según el valor.
- `is_free(-lit)` es lo mismo que `is_free(lit)`: la libertad es de la variable.

## 2. `first_model`

- Recoge los modelos en una lista dentro de `on_model` y devuelve el primero, o `None` si la lista quedó vacía.

## 3. `heuristic_directives`

- Con `n` preferencias, la de índice `i` puede llevar peso `n - i`.
- `f"#heuristic {atomo}. [{peso},{'true' if valor else 'false'}]"`.

## 4. `first_model_domain`

- Dos llamadas a `ctl.add`: una con el programa y otra con las directivas.
- Sin `--heuristic=Domain`, las directivas se aceptan pero no hacen nada.
