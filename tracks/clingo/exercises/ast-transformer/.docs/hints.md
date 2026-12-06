# Pistas

## General

- Hereda de `clingo.ast.Transformer` y escribe métodos `visit_<ASTType>`. Aplica el transformador con `transformer(stm)`.
- Usa siempre `node.update(...)` y devuelve el nodo original cuando no cambies nada.
- La función auxiliar `map_predicate` de la introducción te sirve para las tareas 1 y 2.

## 1. Renombrar un predicado

- `visit_SymbolicAtom` para los átomos y `visit_ShowSignature` para `#show p/n`. En este último, el nombre está en `show.name`.
- No escribas `visit_Function`: renombraría también los términos.

## 2. Añadir un argumento

- Separa la firma con `signature.rsplit("/", 1)` y convierte la aridad con `int`.
- Para convertir el texto del término en un nodo, analiza `f"x({term})."` y saca `stms[1].head.atom.symbol.arguments[0]`.
- El nuevo `Function` es `fn.update(arguments=[*fn.arguments, nodo_termino])`.
- En `ShowSignature`, actualiza `arity`.

## 3. Añadir un literal a cada regla

- Analiza `f":- {literal}."` y saca `stms[1].body[0]`.
- Un `visit_Rule` que devuelva `rule.update(body=[*rule.body, literal])` es todo lo que necesitas. Como no necesitas bajar a los hijos, no hace falta `visit_children`.

## 4. Relajar

- Una restricción tiene `rule.head.ast_type == ASTType.Literal` y `rule.head.atom.ast_type == ASTType.BooleanConstant`.
- No devuelvas `None` desde un `visit_Literal`: filtra la lista `rule.body` dentro de `visit_Rule`.
- Para eliminar la restricción entera, devuelve `None` desde `visit_Rule` (es la raíz de la sentencia) y no la añadas a la lista resultado.
- `lit.sign != Sign.NoSign` detecta tanto `not` como `not not`.

## 5. Resolver lo transformado

- Crea el `ProgramBuilder` con `with ast.ProgramBuilder(ctl) as builder:` y llama a `ctl.ground()` **después** de salir del bloque.
- El callback de `parse_string` puede ser una función interna que aplique `transform` y llame a `builder.add` solo si el resultado no es `None`.
