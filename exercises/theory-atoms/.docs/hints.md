# Pistas

## General

- Compara tipos con `term.type == clingo.TheoryTermType.Number`, etc.
- Los objetos de teoría viven dentro del `Control`. No los guardes más allá de `solve` ni más allá de la vida del `Control`.

## 1. De término de teoría a Python

- Resuelve `Number` y `Symbol` primero, porque no tienen argumentos. Para los demás, convierte `term.arguments` de forma recursiva y empaqueta según el tipo.
- `(term.name, *args)` construye la tupla de una función.

## 2. Evaluar

- Un diccionario `{"+": operator.add, "-": operator.sub, "*": operator.mul}` evita una cadena de `if`.
- Distingue el `-` unario del binario por `len(term.arguments)`.
- Si no es aritmética, `env[str(term)]` ya lanza `KeyError` por sí solo.

## 3. Leer las restricciones

- Construye `{sa.literal: str(sa.symbol) for sa in ctl.symbolic_atoms}` para traducir literales a átomos.
- Un literal negativo `-7` corresponde a `"not " + nombres[7]`.
- `op, bound = atom.guard` separa la guarda. Los átomos sin guarda tienen `atom.guard is None`.
- Filtra por `atom.term.name == "sum"`.

## 4. Comprobar los modelos

- Entre `ground` y `solve`, convierte cada átomo en datos de Python: su texto, `atom.literal`, una lista de `(valor, lista_de_literales_de_la_condición)` y la guarda evaluada.
- En `on_model`, `model.is_true(lit)` funciona con literales positivos. Para uno negativo, usa `not model.is_true(-lit)`.
- `operator.le`, `operator.ge`, `operator.eq`, `operator.lt`, `operator.gt` y `operator.ne` cubren los seis operadores de guarda.
