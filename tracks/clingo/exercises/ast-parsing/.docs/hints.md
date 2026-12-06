# Pistas

## General

- `parse_string` no devuelve nada: pásale `lista.append` como callback.
- Compara tipos con `node.ast_type == ASTType.Rule`, importando `ASTType` desde `clingo.ast`.
- Un recorrido genérico usa `node.child_keys`. Cada hijo puede ser `None`, un `AST` o una secuencia de `AST`.

## 1. Qué sentencias hay

- `ASTType.Rule.name` es `"Rule"`. No necesitas nada más.

## 2. Dónde aparece un predicado

- Busca nodos `SymbolicAtom`, no `Function`. El átomo está en `node.symbol`.
- `SymbolicAtom` no tiene `location`. La posición está en el `Function` de dentro: `node.symbol.location.begin.line` y `.column`.

## 3. Qué se define y qué se usa

- Escribe una función recursiva con un parámetro `where` que valga `"head"` o `"body"`. Empieza con `"head"` para `rule.head` y con `"body"` para cada literal de `rule.body`.
- Al encontrar un `ConditionalLiteral` estando en la cabeza, recorre `literal` con `"head"` y cada elemento de `condition` con `"body"`.
- Para sacar la firma de `SymbolicAtom.symbol` contempla tres casos: `Function`, `UnaryOperation` con `UnaryOperator.Minus` (la negación clásica, con el `Function` en `argument`) y `Pool` (las alternativas están en `arguments`).
- La aridad es `len(function.arguments)`.

## 4. Variables por regla

- Con un generador `walk` como el de la introducción es una comprensión de conjunto: `{n.name for n in walk(rule) if n.ast_type == ASTType.Variable}`.
- No te olvides de descartar `"_"` y de ordenar.
