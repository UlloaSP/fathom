# Pistas

## General

- Importa los constructores desde `clingo.ast`: `ast.Function`, `ast.Literal`, `ast.Rule`…
- Construye de dentro hacia fuera: término, `Function`, `SymbolicAtom`, `Literal`, `Rule`.
- `SymbolicAtom`, `Guard` y `BooleanConstant` no reciben `location`.

## 1. Términos

- Comprueba `isinstance(value, bool)` **antes** que `isinstance(value, int)`.
- `value[0].isupper()` decide si es una variable. Comprueba antes que la cadena no esté vacía.
- `clingo.Symbol` es la clase de todos los símbolos: `isinstance(value, clingo.Symbol)`.

## 2. Literales y reglas

- Un diccionario `{"": Sign.NoSign, "not": Sign.Negation, "not not": Sign.DoubleNegation}` resuelve el signo.
- `ast.Function(LOC, name, [term(a) for a in args], 0)`: el último argumento es `external` y vale 0.
- La cabeza de una restricción es `ast.Literal(LOC, Sign.NoSign, ast.BooleanConstant(False))`.
- Convierte `body` en lista: el constructor espera una secuencia.

## 3. Elecciones

- Cada elemento es `ast.ConditionalLiteral(LOC, literal(name, [o]), [])`.
- Las dos guardas usan `ComparisonOperator.LessEqual`: `Guard(LessEqual, lower)` a la izquierda se lee `lower <= {...}`, y a la derecha se lee `{...} <= upper`.
- La cabeza es `ast.Aggregate(LOC, left_guard, elements, right_guard)`.

## 4. Reubicar

- Hereda de `Transformer` y sobrescribe `visit` (no un `visit_X`). Llama primero a `super().visit(node, *args, **kwargs)` y después actualiza `location` si `"location" in node.keys()`.
- `update` devuelve copias, así que el original queda intacto sin hacer nada más.

## 5. Resolver

- `clingo.Control(["0"], logger=lambda code, msg: messages.append(msg))`.
- El `try` debe envolver el `with ast.ProgramBuilder(...)` **y** el `ctl.ground()`: los errores de variables inseguras saltan en el grounding.
