# Transformar el AST

En `ast-parsing` aprendiste a leer el árbol. Ahora vas a cambiarlo antes de que llegue al grounder. Esto abre una forma de trabajar muy potente: escribes el programa en la forma que te resulta cómoda y una función de Python lo reescribe en la forma que necesita clingo.

Algunos usos reales:

- **Sellado temporal.** Escribes `at(robot, pos)` y un preprocesador lo convierte en `at(robot, pos, t)` dentro de una parte `#program step(t)` para resolver de forma incremental.
- **Espacios de nombres.** Combinas dos módulos que usan el mismo predicado `node/1` con significados distintos y renombras uno antes de juntarlos.
- **Interruptores.** Añades `not off` a cada regla de un módulo para poder desactivarlo entero con un solo hecho o un átomo externo.
- **Análisis.** Quitas la negación y las restricciones para obtener una sobreaproximación barata de lo que el programa puede derivar.

Todo esto podría intentarse con expresiones regulares sobre el texto. Funciona hasta el día en que un predicado aparece como término (`q(p)`), dentro de una cadena (`"p(1)"`), en un comentario o partido en dos líneas. El AST no tiene esos problemas porque ya distingue átomos de términos, y cadenas de código.

## El protocolo de `Transformer`

`clingo.ast.Transformer` es una clase base de Python puro. Su código cabe en una pantalla y conviene entenderlo entero, porque su comportamiento tiene consecuencias que no son obvias.

```python
class Transformer:
    def visit(self, ast, *args, **kwargs):
        attr = "visit_" + str(ast.ast_type).replace("ASTType.", "")
        if hasattr(self, attr):
            return getattr(self, attr)(ast, *args, **kwargs)
        return ast.update(**self.visit_children(ast, *args, **kwargs))

    def visit_children(self, ast, *args, **kwargs):
        update = {}
        for key in ast.child_keys:
            old = getattr(ast, key)
            new = self._dispatch(old, *args, **kwargs)
            if new is not old:
                update[key] = new
        return update

    def __call__(self, ast, *args, **kwargs):
        return self.visit(ast, *args, **kwargs)
```

(Simplificado; el original también despacha secuencias y `None`.) De aquí salen cinco reglas.

### 1. El nombre del método elige el tipo de nodo

Para un nodo `SymbolicAtom`, `visit` busca un método llamado `visit_SymbolicAtom`. Si no existe, visita los hijos. Un error de mayúsculas (`visit_symbolicatom`) no produce ningún error: el método nunca se llama y el transformador no hace nada.

### 2. Si defines `visit_X`, los hijos de X son cosa tuya

En cuanto escribes `visit_Rule`, el `Transformer` deja de bajar por las reglas. Si además tienes un `visit_Variable`, no se ejecutará para las variables de esas reglas:

```python
class Broken(Transformer):
    def visit_Rule(self, rule):
        return rule                       # nunca baja a los hijos

    def visit_Variable(self, var):
        return var.update(name=var.name + "1")   # nunca se llama
```

Para seguir bajando, llama tú a `visit_children` y aplica el resultado:

```python
    def visit_Rule(self, rule):
        rule = rule.update(**self.visit_children(rule))
        # ... y aquí, tu cambio sobre la regla ya transformada
        return rule
```

`visit_children` devuelve un diccionario solo con los hijos que cambiaron, listo para `update`.

### 3. La identidad es la señal de cambio

El transformador decide si algo cambió comparando con `is`, no con `==`. Si un método devuelve **el mismo objeto** que recibió, el padre no se copia. Si devuelve un objeto distinto, el padre se reconstruye con `update`. Por eso los métodos que no cambian nada deben devolver exactamente el nodo recibido, y por eso conviene escribir:

```python
return atom if symbol is atom.symbol else atom.update(symbol=symbol)
```

en vez de llamar siempre a `update`. Las dos versiones dan el mismo resultado, pero la segunda copia nodos sin necesidad.

### 4. Los argumentos extra bajan por el árbol

Todo lo que pases a `visit` llega a cada método `visit_X` del recorrido:

```python
class Depth(Transformer):
    def visit_Rule(self, rule, depth=0):
        return rule.update(**self.visit_children(rule, depth + 1))

    def visit_Variable(self, var, depth=0):
        print(var.name, depth)            # X 1
        return var
```

Es la forma idiomática de transmitir contexto, como “estoy en la cabeza” o “estoy dentro de un agregado”, sin variables de instancia que haya que restaurar a mano.

### 5. Devolver `None` no borra un nodo

Es la trampa más frecuente. Parece natural que un `visit_Literal` que devuelve `None` elimine el literal del cuerpo:

```python
class DropNegative(Transformer):
    def visit_Literal(self, lit):
        if lit.sign == Sign.Negation:
            return None
        return lit
```

En clingo 5.8 esto revienta con un error poco descriptivo:

```text
AttributeError: 'NoneType' object has no attribute '_rep'
```

El `None` acaba dentro de la lista nueva del cuerpo y, al reconstruir la regla, la capa de C intenta leer su representación interna. `None` solo es válido en hijos **opcionales** que aceptan ausencia, como `right_guard` de un agregado. Para eliminar elementos de una secuencia, actúa un nivel más arriba, en el padre que contiene la secuencia:

```python
class DropNegative(Transformer):
    def visit_Rule(self, rule):
        body = [lit for lit in rule.body if lit.sign == Sign.NoSign]
        return rule.update(body=body)
```

Sí puedes devolver `None` desde el nodo **raíz**, la sentencia. Ahí no hay padre que reconstruir: eres tú quien recibe el resultado de `transformer(stm)` y decide qué hacer. Es la forma habitual de eliminar sentencias completas.

## `update` copia, la asignación muta

Los nodos AST son **mutables**. Esto funciona y modifica el árbol en el sitio:

```python
rule.head = otra_cosa
rule.body.append(literal)
fn.name = "nuevo"
```

`update`, en cambio, devuelve un nodo **nuevo** con los atributos cambiados y deja intacto el original:

```python
>>> r2 = rule.update(body=[])
>>> str(r2), str(rule)
('p(X).', 'p(X) :- q(X).')
```

Dentro de un `Transformer` usa siempre `update`. Si mutas en el sitio, devuelves el mismo objeto, el transformador cree que no ha cambiado nada y, además, has modificado el árbol original, que quizá otra parte de tu código sigue usando:

```python
class Mut(Transformer):
    def visit_Function(self, f):
        f.name = "zz"
        return f

out = Mut()(rule)
# out is rule  →  True. El original también dice zz(X) :- zz(X).
```

Hay una sutileza relacionada con compartir nodos. Si insertas **el mismo** nodo en varios sitios (por ejemplo, el término `t` que añades como argumento a cien átomos), el árbol resultante contiene cien referencias a un único objeto. Es correcto y eficiente mientras nadie lo mute. Si más adelante alguien hace `term.name = ...` sobre uno, cambiarán los cien. `copy.deepcopy(node)` está disponible cuando necesites independencia real.

## Átomos, no términos

Ya lo viste en `ast-parsing`: un `Function` puede ser predicado o término. Un `visit_Function` que renombra `p` también renombrará la `p` de `q(p)` y de `f(p(1))`. El punto de entrada correcto es `visit_SymbolicAtom`, actuando sobre su `symbol`.

Ese `symbol` puede tener tres formas (`Function`, `UnaryOperation` con `Minus` para `-p`, y `Pool` para `p(1;2)`), así que conviene una función auxiliar que encuentre el `Function` que hace de predicado:

```python
def map_predicate(term, fn):
    if term.ast_type == ASTType.Function:
        return fn(term)
    if term.ast_type == ASTType.UnaryOperation and term.operator_type == UnaryOperator.Minus:
        inner = map_predicate(term.argument, fn)
        return term if inner is term.argument else term.update(argument=inner)
    if term.ast_type == ASTType.Pool:
        alts = [map_predicate(a, fn) for a in term.arguments]
        if all(n is o for n, o in zip(alts, term.arguments)):
            return term
        return term.update(arguments=alts)
    return term
```

### Predicados que no son átomos

Hay sentencias que nombran predicados sin contener ningún `SymbolicAtom`. Un renombrado que se olvide de ellas produce un programa que funciona pero muestra o proyecta lo que no debe:

| sentencia | nodo | dónde está el predicado |
|---|---|---|
| `#show p/1.` | `ShowSignature` | atributos `name`, `arity`, `positive` |
| `#project p/1.` | `ProjectSignature` | atributos `name`, `arity`, `positive` |
| `#defined p/1.` | `Defined` | atributos `name`, `arity`, `positive` |

Esos atributos no son hijos (`child_keys` está vacío), así que el recorrido por defecto no los toca. Necesitas un `visit_ShowSignature` explícito.

En cambio, `#show p(X) : p(X).` es un `ShowTerm`: lo que va antes de los dos puntos es un **término** que se imprime, no un átomo. Después del renombrado queda `#show p(X) : r(X).`, que es exactamente lo correcto: se sigue mostrando el término `p(X)` cada vez que `r(X)` es verdadero.

## Fabricar el nodo que vas a insertar

Para añadir `not off` a cada regla necesitas un nodo `Literal`. Puedes construirlo a mano (lo harás en `ast-building`), pero hay un atajo práctico: analizar un programa mínimo que lo contenga y sacarlo del árbol.

```python
def parse_literal(text):
    stms = []
    ast.parse_string(f":- {text}.", stms.append)
    return stms[1].body[0]          # stms[0] es el #program base. implícito

def parse_term(text):
    stms = []
    ast.parse_string(f"x({text}).", stms.append)
    return stms[1].head.atom.symbol.arguments[0]
```

El nodo trae una ubicación que apunta a `<string>:1:…`, la del programa auxiliar. Si un error de grounding se produce en ese literal, el mensaje señalará esa posición falsa. Para herramientas internas es aceptable; para una herramienta pública, reescribe la ubicación (lo harás en `ast-building`).

## Lo que `str()` añade

Al reconstruir el programa como texto verás algunas normalizaciones nuevas, además de las de `ast-parsing`:

| original | `str()` |
|---|---|
| `#external p(5).` | `#external p(5). [false]` |
| `not p(X+1)` | `not p((X+1))` |
| `p(1;2)` con un argumento añadido | `p(1,z;2,z)` |

El `[false]` es el valor inicial por defecto de un átomo externo, que el parser hace explícito. Los paréntesis rodean cada operación binaria. Nada de esto cambia el significado.

## Del AST al Control: `ProgramBuilder`

Para resolver un programa transformado no hace falta volver a texto. `ProgramBuilder` recibe nodos directamente:

```python
ctl = clingo.Control(["0"])
with ast.ProgramBuilder(ctl) as builder:
    ast.parse_string(program, lambda stm: builder.add(transformer(stm)))
ctl.ground()
```

Así es, en esencia, como funciona `Control.add`. Dos detalles que el código de arriba ya respeta y que no avisan si los incumples:

1. **Los nodos se confirman al salir del `with`.** Si haces `ctl.ground()` dentro del bloque, el grounder no ve nada de lo añadido y el modelo sale vacío. Sin error.
2. **Sin `with` no se confirma nada.** `ProgramBuilder(ctl).add(stm)` sin bloque `with` tampoco falla: simplemente pierde las sentencias.

Las sentencias `#program` que lleguen al builder se respetan: lo que venga detrás de `#program step(t).` va a la parte `step` y no se instancia con un simple `ctl.ground()`. El `#program base.` implícito que emite el parser es justo lo que garantiza que lo primero vaya a `base`.

## Relajar un programa

La tarea 4 implementa una transformación con fundamento teórico. Quita todas las restricciones y todos los literales con `not` de los cuerpos. El resultado es un programa sin negación, y un programa así tiene un comportamiento muy predecible:

- **Quitar literales negativos** solo puede hacer que una regla se aplique en más casos, nunca en menos.
- **Quitar restricciones** solo puede eliminar filtros, nunca añadirlos.

Para programas con reglas normales, cada átomo que es verdadero en algún answer set del original es verdadero también en el modelo mínimo del relajado. Es una **sobreaproximación**: te dice qué átomos *pueden* aparecer, aunque no todos lo harán. Con elecciones `{x}` el relajado tiene varios modelos y la cota es su unión.

Es una idea cercana a la que usa el propio gringo al instanciar: para decidir qué instancias de una regla merece la pena generar, necesita saber qué átomos podrían llegar a ser verdaderos, y los literales negativos sobre átomos aún indecisos no le permiten descartar nada. Tu versión es más tosca, pero el razonamiento es el mismo.

## Errores frecuentes

| síntoma | causa |
|---|---|
| el transformador no hace nada | el nombre del método no coincide con el `ASTType`, o un `visit_X` superior no baja a los hijos |
| `AttributeError: 'NoneType' object has no attribute '_rep'` | devolviste `None` para un elemento de una secuencia |
| el árbol original también cambió | mutaste en el sitio en vez de usar `update` |
| se renombraron términos | usaste `visit_Function` en vez de `visit_SymbolicAtom` |
| `#show` sigue mostrando el nombre viejo | faltó `visit_ShowSignature` |
| el modelo sale vacío tras usar `ProgramBuilder` | `ground` dentro del `with`, o builder sin `with` |
| los mensajes de error señalan `<string>:1:4` | el nodo insertado viene de un programa auxiliar |

## Para seguir

- Referencia de `Transformer` y `ProgramBuilder`: <https://potassco.org/clingo/python-api/5.8/clingo/ast.html>
- El código fuente de `Transformer` está en `clingo/ast.py` de tu instalación. Leerlo lleva cinco minutos y ahorra horas.
- Experimento: escribe un transformador que añada un argumento de tiempo `t` a todos los predicados *fluyentes* de un dominio de planificación, y combínalo con lo que aprendiste en `program-parts` para generar las partes `step(t)` de forma automática.
