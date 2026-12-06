# Construir el AST

Los dos ejercicios anteriores partían siempre de texto: lo analizabas, lo leías y lo transformabas. Pero muchas veces el programa no existe como texto. Lo generas tú a partir de otros datos: una especificación en YAML, una tabla de una base de datos, la configuración de un producto, las reglas que un usuario ha montado en una interfaz gráfica.

La solución obvia es concatenar cadenas y llamar a `Control.add`. Este ejercicio te enseña la alternativa, construir el árbol directamente, y sobre todo cuándo merece la pena.

## Texto o árbol

Generar texto es rápido de escribir y fácil de depurar: imprimes la cadena y la lees. Tiene tres debilidades que aparecen tarde.

**Inyección.** Si un dato del usuario acaba dentro del programa, el usuario puede escribir código:

```python
name = "x). evil(1"
ctl.add(f"color({name}).")
# el grounder lee DOS hechos: color(x). y evil(1).
```

Construyendo el árbol, ese nombre se convierte en **un único símbolo**, por extraño que sea. No se vuelve a analizar, así que no puede escapar:

```python
weird = clingo.Function("x). evil(1")
# rule(literal("color", [weird]))  →  un solo átomo, color/1
```

**Escapado.** Las cadenas de ASP necesitan comillas y barras invertidas escapadas. Con `clingo.String(texto)` el escapado es cosa de clingo, y `str()` lo hace bien: `clingo.String('di "hola"')` se imprime como `"di \"hola\""`.

**Ubicaciones.** Con texto generado, los mensajes de error señalan líneas de una cadena que el usuario nunca vio. Con un árbol puedes hacer que cada regla diga de dónde viene: `spec.yaml:12:1`. Lo harás en la tarea 4.

A cambio, el árbol es más verboso. Para cuatro hechos de prueba, el texto gana. Para un generador que procesa datos externos o que otros van a usar, el árbol suele compensar.

## Las capas de una regla

Construir un nodo es llamar a una función de `clingo.ast` con sus atributos en orden. Las firmas en clingo 5.8 son:

```python
ast.Position(filename, line, column)
ast.Location(begin, end)

ast.SymbolicTerm(location, symbol)                 # término a partir de un clingo.Symbol
ast.Variable(location, name)
ast.Function(location, name, arguments, external)  # external: 0 casi siempre

ast.SymbolicAtom(symbol)                           # sin location
ast.BooleanConstant(value)                         # #true / #false, sin location
ast.Literal(location, sign, atom)

ast.Rule(location, head, body)

ast.Guard(comparison, term)                        # sin location
ast.ConditionalLiteral(location, literal, condition)
ast.Aggregate(location, left_guard, elements, right_guard)
```

Una regla se construye de dentro hacia fuera, siguiendo las mismas capas que viste al leer el árbol:

```text
término       Variable 'X'  /  SymbolicTerm 1
   ▼
Function      p(X)                     ← predicado con sus argumentos
   ▼
SymbolicAtom  p(X)                     ← "esto es un átomo"
   ▼
Literal       not p(X)                 ← signo
   ▼
Rule          q :- not p(X).           ← cabeza y cuerpo
```

```python
from clingo import ast
import clingo

pos = ast.Position("<generated>", 1, 1)
loc = ast.Location(pos, pos)

x = ast.Variable(loc, "X")
p = ast.Literal(loc, ast.Sign.Negation, ast.SymbolicAtom(ast.Function(loc, "p", [x], 0)))
q = ast.Literal(loc, ast.Sign.NoSign, ast.SymbolicAtom(ast.Function(loc, "q", [x], 0)))
print(ast.Rule(loc, q, [p]))            # q(X) :- not p(X).
```

Es mucho código para una regla. Por eso la tarea de este ejercicio consiste en escribir **funciones auxiliares** (`term`, `literal`, `rule`, `choice`) que esconden las capas. Así es como se trabaja en la práctica: nadie escribe `ast.Literal(loc, ast.Sign.NoSign, ast.SymbolicAtom(...))` más de dos veces.

## Términos: dos maneras de decir lo mismo

Un término constante se puede construir de dos formas:

```python
ast.SymbolicTerm(loc, clingo.Function("edge", [clingo.Number(1)]))   # un Symbol ya hecho
ast.Function(loc, "edge", [ast.SymbolicTerm(loc, clingo.Number(1))], 0)   # nodo a nodo
```

Las dos se imprimen igual (`edge(1)`) y se instancian igual. Pero **no son iguales** para `==`:

```python
>>> a1 = ast.SymbolicAtom(ast.Function(loc, "edge", [ast.SymbolicTerm(loc, clingo.Number(1))], 0))
>>> a2 = ast.SymbolicAtom(ast.SymbolicTerm(loc, clingo.Function("edge", [clingo.Number(1)])))
>>> str(a1) == str(a2), a1 == a2
(True, False)
```

La igualdad compara la estructura del árbol, no lo que significa. Lo mismo pasa con los negativos: el parser lee `-3` como `UnaryOperation(Minus, 3)`, mientras que `SymbolicTerm(loc, Number(-3))` es una hoja. Si necesitas comparar un árbol construido con uno analizado, imita lo que hace el parser:

| en el texto | lo que produce el parser |
|---|---|
| `a` (constante como argumento) | `SymbolicTerm` con `Function("a")` |
| `"s"` | `SymbolicTerm` con `String("s")` |
| `f(1)` | `Function` con argumentos, **no** un `SymbolicTerm` |
| `-3` | `UnaryOperation` con `Minus` sobre `SymbolicTerm(3)` |
| `X` | `Variable` |
| `p(...)` como átomo | `SymbolicAtom` sobre `Function` |

Para comparar resultados de forma robusta, compara `str()`. Para comprobar que se comportan igual, resuelve los dos y compara los modelos. Los tests de este ejercicio hacen las dos cosas.

## Nadie valida los nombres

Ni `clingo.Function` ni `ast.Function` ni `ast.Variable` comprueban que el nombre sea un identificador válido:

```python
>>> ast.Function(loc, "Bad", [], 0)       # un predicado en mayúscula
Bad
>>> ast.Variable(loc, "x")                # una variable en minúscula
x
```

Las dos se aceptan, y la variable en minúscula **funciona como variable** al instanciar. El problema aparece si conviertes el árbol en texto y lo vuelves a leer: `x` se leerá como constante y `Bad` como variable. Y `clingo.Function("x). evil(1")` imprime `x). evil(1`, un texto que se analiza como algo totalmente distinto.

La consecuencia práctica: **`str()` de un AST construido no siempre se puede volver a analizar con el mismo significado**. Si tu herramienta guarda programas generados como texto, valida los nombres antes. Si los envía directamente al `Control` con `ProgramBuilder`, no hace falta, porque nunca pasan por el parser.

## Signos, booleanos y cabezas vacías

`Literal.sign` acepta los valores de `ast.Sign`:

| valor | texto |
|---|---|
| `Sign.NoSign` | `p` |
| `Sign.Negation` | `not p` |
| `Sign.DoubleNegation` | `not not p` |

Una restricción `:- cuerpo.` no tiene cabeza en el texto, pero en el árbol sí: es un literal sobre `BooleanConstant(False)`, que se imprime `#false`. Con `BooleanConstant(True)` obtienes `#true`, una cabeza que siempre se cumple.

## Agregados y guardas

Una elección es una regla cuya cabeza es un `Aggregate`. Sus elementos son `ConditionalLiteral` y sus cotas son dos `Guard` opcionales:

```text
  1  <=  { pick(a); pick(b); pick(c) }  <=  2
  └── left_guard ──┘  └── elements ──┘  └── right_guard ──┘
      Guard(LessEqual, 1)                    Guard(LessEqual, 2)
```

El operador de cada guarda se lee **desde el término hacia el agregado** en la izquierda y **desde el agregado hacia el término** en la derecha:

- `left_guard = Guard(LessEqual, 1)` significa `1 <= { ... }`.
- `right_guard = Guard(LessEqual, 2)` significa `{ ... } <= 2`.

Así se explica una normalización que viste en `ast-parsing`: el parser convierte `{ p } 1` (cota superior implícita a la derecha) en `1 >= { p }`. Movió la guarda a la izquierda y le dio la vuelta al operador para que siga diciendo lo mismo. Si quieres una cota ausente, pasa `None`.

## Ubicaciones: decir de dónde viene cada cosa

Cada nodo construido necesita una `Location`. Lo cómodo es usar una sola, ficticia, para todo:

```python
_pos = ast.Position("<generated>", 1, 1)
LOC = ast.Location(_pos, _pos)
```

Funciona, pero entonces todos los errores dicen `<generated>:1:1`. Si tu generador lee una especificación, es mucho más útil que cada regla apunte a la entrada que la produjo. clingo usa la ubicación en sus mensajes tal cual se la des:

```text
spec.yaml:12:1: error: unsafe variables in:
  p(X):-[#inc_base].
spec.yaml:12:1: note: 'X' is unsafe
```

(El `[#inc_base]` es un literal interno que gringo añade a cada regla de la parte `base`. Lo verás en mensajes de error de vez en cuando; no viene de tu programa.)

Hay un detalle importante sobre **cuándo** aparece ese error: no al añadir la regla con `ProgramBuilder.add`, sino al hacer `ctl.ground()`. El builder acepta reglas inseguras sin quejarse. Por eso tu `solve_statements` debe capturar el `RuntimeError` alrededor del grounding, no solo alrededor del `add`.

Para cambiar la ubicación de un árbol entero (por ejemplo, uno que construiste con `LOC` o uno que salió de un programa auxiliar), sirve un `Transformer` que sobrescriba `visit` en vez de un `visit_X` concreto:

```python
class Relocate(Transformer):
    def __init__(self, location):
        self.location = location

    def visit(self, node, *args, **kwargs):
        node = super().visit(node, *args, **kwargs)     # primero los hijos
        if "location" in node.keys():
            node = node.update(location=self.location)
        return node
```

`super().visit` hace el recorrido por defecto, y ese recorrido vuelve a llamar a tu `visit` para cada hijo. El resultado es un recorrido completo que toca todos los nodos con `location` y se salta los que no la tienen (`SymbolicAtom`, `Guard`, `BooleanConstant`). Como usa `update`, el árbol original queda intacto.

## `bool` es un `int`

Un último detalle de Python que importa al convertir datos en términos:

```python
>>> isinstance(True, int)
True
```

Si tu conversor comprueba `isinstance(value, int)` primero, `True` se convierte en el número 1 sin que nadie lo note. ASP no tiene booleanos como términos. Lo honesto es rechazarlos con un `TypeError`, y para eso hay que comprobar `bool` **antes** que `int`.

## Errores frecuentes

| síntoma | causa |
|---|---|
| `TypeError` al llamar a un constructor | atributos en otro orden o falta `location` (`Function` lleva cuatro argumentos) |
| `a == b` es `False` aunque `str(a) == str(b)` | uno usa `SymbolicTerm(Function)` y el otro `Function`, o un negativo como hoja frente a `UnaryOperation` |
| `True` aparece como `1` en el programa | comprobaste `int` antes que `bool` |
| el texto generado se lee distinto al reanalizarlo | nombres no validados: `ast.Function` y `ast.Variable` aceptan cualquier cadena |
| los errores señalan `<generated>:1:1` | todas las reglas comparten la ubicación ficticia |
| el error de variable insegura no salta en `add` | aparece al hacer `ground`; captura allí el `RuntimeError` |
| el grounding no ve las reglas | `ground` dentro del `with` del `ProgramBuilder` |

## Para seguir

- Referencia de los constructores de nodos: <https://potassco.org/clingo/python-api/5.8/clingo/ast.html>
- Para ver cómo construye el parser un nodo, imprime `repr(stm)`: muestra la cadena de constructores (`ast.Rule(Location(...), ast.Literal(...), [...])`) casi tal como la escribirías.
- Experimento: escribe un generador que lea un grafo de un CSV y produzca la codificación del coloreado como lista de nodos AST, con cada hecho `edge/2` ubicado en la línea del CSV de la que salió. Introduce un error a propósito y comprueba que clingo señala la línea correcta.
