# Leer el AST

Hasta ahora has tratado los programas como cadenas opacas: se las das a `Control.add` y clingo hace el resto. Pero entre el texto y el grounding hay una fase intermedia que puedes ver y tocar: el **árbol de sintaxis abstracta** (AST). Es la estructura que construye el parser de gringo antes de instanciar nada, y el módulo `clingo.ast` te la entrega nodo a nodo.

Con el AST puedes escribir herramientas *sobre* ASP: un linter que avise de predicados que nadie define, un preprocesador que añada un argumento de tiempo a ciertos predicados, un generador de documentación, un traductor de tu propio lenguaje a ASP. Este ejercicio trata de leer el árbol. Los dos siguientes, de transformarlo y de construirlo desde cero.

## Dónde encaja el AST

```text
                 parse_string / parse_files            ProgramBuilder
 texto ASP  ─────────────────────────────────▶  AST  ─────────────────▶  Control
                    (parser de gringo)            │     (las partes del programa)
                                                  ▼
                                           tu código Python
```

`Control.add` hace por dentro exactamente esto: analiza el texto y pasa cada sentencia a un `ProgramBuilder`. Cuando usas `clingo.ast` directamente, partes ese camino en dos y te metes en medio. El árbol que ves no es una aproximación ni una reconstrucción. Es el mismo que va a usar el grounder.

## `parse_string` no devuelve nada

```python
from clingo import ast

statements = []
ast.parse_string("p(X) :- q(X), not r(X).", statements.append)
```

La firma completa en clingo 5.8 es:

```python
ast.parse_string(program, callback, control=None, logger=None, message_limit=20)
ast.parse_files(files, callback, control=None, logger=None, message_limit=20)
```

No hay valor de retorno. El parser trabaja en *streaming*: llama a `callback` una vez por **sentencia** según las va reconociendo. Una sentencia es cualquier cosa que acaba en punto en el nivel superior: una regla, un `#show`, un `#const`, un `#program`… Si quieres una lista, la construyes tú, como arriba con `statements.append`.

El parámetro `control` solo sirve para un caso raro: leer ficheros en formato ASPIF (programas ya instanciados), cuyas reglas ground se envían directamente al `Control`. Para texto ASP normal no lo necesitas.

Un error de sintaxis se comporta como en `Control.add`, con un matiz:

```python
>>> ast.parse_string("a :- b,, .", print)
<string>:1:8-9: error: syntax error, unexpected ","     # ← por stderr o logger
RuntimeError: syntax error                             # ← la excepción
```

Aquí el mensaje de la excepción es `syntax error`, no `parsing failed` como en `Control.add`. Si escribes código que reconoce errores por el texto del mensaje, no te fíes de que sea el mismo en las dos rutas.

## La sentencia que no escribiste

Analiza `a.` y cuenta las sentencias que recibe el callback:

```python
>>> stms = []
>>> ast.parse_string("a.", stms.append)
>>> [str(s) for s in stms]
['#program base.', 'a.']
```

Son dos. El parser **siempre** emite primero un `#program base.`, aunque el programa esté vacío. Tiene sentido: cada regla pertenece a una parte del programa, y el `ProgramBuilder` necesita saber a cuál antes de recibir la primera. Este nodo se distingue porque su ubicación tiene ancho cero, empieza y acaba en `1:1`:

```text
Program  location = <string>:1:1 – <string>:1:1   name = 'base'   parameters = []
```

Cualquier herramienta que reconstruya el programa sentencia a sentencia verá este `#program base.` extra. Es inofensivo, porque repetir `#program base.` no cambia nada, pero rompe comparaciones ingenuas con el texto original.

## Los comentarios también son sentencias

En clingo 5.8 los comentarios llegan al callback como nodos de tipo `Comment`:

```python
>>> stms = []
>>> ast.parse_string("% uno\na. %* dos *%", stms.append)
>>> [s.ast_type.name for s in stms]
['Program', 'Comment', 'Rule', 'Comment']
```

Cada `Comment` tiene `value` (el texto, con `%` incluido) y `comment_type` (`CommentType.Line` o `CommentType.Block`). Las versiones anteriores de clingo los descartaban, y mucho código y muchos tutoriales en internet dan por hecho que el callback solo recibe sentencias “de verdad”. Si tu herramienta hace `stm.head` sobre cada sentencia, un comentario la rompe. Filtra siempre por `ast_type`.

## Anatomía de un nodo

Cada nodo es un `clingo.ast.AST`. No hay una clase de Python por tipo de nodo: hay una sola clase y un campo `ast_type` que dice qué es.

```python
>>> rule = stms[1]           # p(X) :- q(X), not r(X).
>>> rule.ast_type
<ASTType.Rule: ...>
>>> rule.keys()
['location', 'head', 'body']
>>> rule.child_keys
['head', 'body']
```

Hay dos listas de nombres de atributo y conviene no confundirlas:

| método | qué devuelve |
|---|---|
| `keys()` | todos los atributos del nodo: hijos, valores simples y `location` |
| `child_keys` | solo los atributos que contienen otros nodos AST (o secuencias de ellos) |

Por ejemplo, un `Function` tiene `keys() == ['location', 'name', 'arguments', 'external']`, pero `child_keys == ['arguments']`. `name` es una cadena y `external` un entero: no son nodos. Un recorrido genérico del árbol se apoya en `child_keys`, y una función que imprime todo el nodo, en `keys()`.

Los atributos se leen como atributos normales de Python: `rule.head`, `rule.body[0].sign`, `fn.name`. Las listas de hijos son `ASTSequence`, una secuencia mutable que se comporta como una lista.

### El árbol de una regla

Para `p(X) :- q(X,Y), not r(Y).` el árbol es este:

```text
Rule
├── head: Literal (sign=NoSign)
│   └── atom: SymbolicAtom
│       └── symbol: Function (name='p', external=0)
│           └── arguments: [Variable 'X']
└── body: [
    Literal (sign=NoSign)
    │   └── atom: SymbolicAtom
    │       └── symbol: Function 'q'
    │           └── arguments: [Variable 'X', Variable 'Y']
    Literal (sign=Negation)
        └── atom: SymbolicAtom
            └── symbol: Function 'r'
                └── arguments: [Variable 'Y']
  ]
```

Fíjate en las capas: un **literal** envuelve un **átomo**, y un átomo simbólico envuelve un **término**. El `not` vive en el literal (`sign`), no en el átomo. Y el término de dentro es un `Function`, el mismo tipo de nodo que se usa para `f(X)` dentro de un argumento.

## Átomo o término: el contexto decide

Esta es la idea que más cuesta interiorizar. En la sintaxis de clingo, `p(f(1))` contiene dos `Function`: `p` y `f`. Solo `p` es un átomo. La diferencia no está en el nodo `Function`, que es idéntico en los dos casos, sino en su padre:

```text
SymbolicAtom                    ← esto convierte a p en átomo
└── Function 'p'
    └── Function 'f'            ← esto es solo un término
        └── SymbolicTerm 1
```

Si buscas un predicado recorriendo todos los `Function`, encontrarás también los términos que se llaman igual. La forma correcta es buscar nodos `SymbolicAtom` y mirar su `symbol`. Y dentro de ese `symbol` pueden aparecer tres formas:

| forma en el texto | nodo bajo `SymbolicAtom.symbol` |
|---|---|
| `p(X)` | `Function` |
| `-p(X)` (negación clásica) | `UnaryOperation` con `operator_type == UnaryOperator.Minus` y el `Function` en `argument` |
| `p(1;2,3)` | `Pool` cuyos `arguments` son las alternativas: `p(1)` y `p(2,3)` |

El tercer caso merece un comentario. Un *pool* como `p(1;2,3)` no es un término con un argumento raro. El parser lo **saca hacia fuera** y lo convierte en una lista de átomos alternativos. Por eso un mismo átomo del texto puede aportar firmas distintas: `p/1` y `p/2`.

`SymbolicAtom` es también uno de los pocos nodos sin `location`: si la pides, obtienes `AttributeError: no attribute: location`. La posición está en el `Function` de dentro (y en el `Literal` de fuera).

## Las caras de una cabeza

Un cuerpo es siempre una secuencia de literales (o de literales condicionales, en casos menos frecuentes). La cabeza es más variada:

| texto | `rule.head.ast_type` | dónde están los átomos de cabeza |
|---|---|---|
| `a :- b.` | `Literal` | `head.atom` |
| `:- b.` | `Literal` con `BooleanConstant` | ninguno: la cabeza es `#false` |
| `a; -b :- c.` | `Disjunction` | `elements[i].literal` |
| `{ p(X) : d(X) } :- c.` | `Aggregate` | `elements[i].literal` |
| `#count { X : p(X) : d(X) } = 1.` | `HeadAggregate` | `elements[i].condition.literal` |

En las tres últimas formas los elementos son `ConditionalLiteral`: un literal y una **condición**. En `{ p(X) : d(X) }`, `p(X)` es lo que la regla puede derivar y `d(X)` es una condición que se comprueba, igual que un cuerpo. Si clasificas predicados en “definidos” y “usados”, `d` está entre los usados aunque aparezca a la izquierda de `:-`.

Fíjate también en que una regla de elección tiene cabeza `Aggregate`, no `HeadAggregate`. Este último tipo es solo para agregados con función explícita (`#count`, `#sum`…) en la cabeza.

## `str()` normaliza, no reproduce

`str(nodo)` devuelve sintaxis ASP válida, pero no la que escribiste:

| escribes | `str()` devuelve |
|---|---|
| `p(X) :- q(X), r(X).` | `p(X) :- q(X); r(X).` |
| `:- a.` | `#false :- a.` |
| `{ p } 1.` | `1 >= { p }.` |
| `a :- #count { X : s(X) } > 2.` | `a :- 2 < #count { X: s(X) }.` |
| `c :- t(1..2;5).` | `c :- t((1..2);5).` |
| `#const n=3.` | `#const n = 3.` |

Los separadores del cuerpo pasan a ser `;`, que en clingo es equivalente a `,` en ese contexto. Las guardas de agregados se mueven a la izquierda invirtiendo el operador. Las restricciones ganan su cabeza implícita `#false`. Para comparar ASTs en tests, `str()` es perfecto porque es determinista. Para mostrar mensajes al usuario sobre *su* código, usa las ubicaciones y señala el texto original.

## Ubicaciones

Casi todos los nodos tienen `location`, un `Location(begin, end)` formado por dos `Position(filename, line, column)`:

```python
>>> fn = rule.head.atom.symbol
>>> fn.location.begin
Position(filename='<string>', line=1, column=1)
>>> fn.location.end
Position(filename='<string>', line=1, column=5)
```

- Las líneas y las columnas empiezan en **1**.
- `end` es **exclusivo**: apunta a la columna siguiente al último carácter. `a.` ocupa las columnas 1 y 2, y la regla termina en la 3.
- Las columnas cuentan caracteres, espacios incluidos.
- Con `parse_string` el nombre de fichero es `'<string>'`. Con `parse_files` es la ruta que pasaste.

Los mensajes de clingo usan el mismo formato: `<string>:1:8-9` significa línea 1, columnas 8 a 9 (exclusiva). Si construyes tus propios mensajes de error con estas posiciones, se alinearán con los del sistema.

### La igualdad ignora la ubicación

Dos nodos son iguales si representan la misma sintaxis, aunque estén en sitios distintos:

```python
>>> a, b = [], []
>>> ast.parse_string("p(X) :- q(X).", a.append)
>>> ast.parse_string("\n\n   p(X) :- q(X).", b.append)
>>> a[1] == b[1]
True
```

Los nodos también son *hashables*, así que puedes meterlos en conjuntos o usarlos como claves. Es útil para detectar reglas duplicadas, pero cuidado: los nodos son **mutables** (lo verás en `ast-transformer`), y mutar un nodo que está dentro de un conjunto es tan mala idea como en cualquier otra estructura de Python.

## Valores numéricos con nombre de enum

Varios atributos son enteros con un enum asociado. Compara siempre contra el enum, nunca contra el número:

| atributo | enum | valores |
|---|---|---|
| `Literal.sign` | `ast.Sign` | `NoSign`, `Negation` (`not`), `DoubleNegation` (`not not`) |
| `Guard.comparison`, `Comparison` | `ast.ComparisonOperator` | `Equal`, `NotEqual`, `LessThan`… |
| `UnaryOperation.operator_type` | `ast.UnaryOperator` | `Minus`, `Negation` (`~`), `Absolute` (`|X|`) |
| `Comment.comment_type` | `ast.CommentType` | `Line`, `Block` |

Los valores numéricos no siguen el orden que esperarías. `ComparisonOperator.GreaterThan` vale 0 y `Equal` vale 5. Un `if guard.comparison == 0` es correcto por casualidad y no se entiende.

## Recorrer el árbol

No hay un método `walk` incorporado, pero con `child_keys` se escribe en pocas líneas:

```python
from clingo.ast import AST

def walk(node):
    yield node
    for key in node.child_keys:
        child = getattr(node, key)
        if child is None:          # hijos opcionales, como una guarda ausente
            continue
        if isinstance(child, AST):
            yield from walk(child)
        else:                      # ASTSequence
            for item in child:
                yield from walk(item)
```

Tres detalles que este código ya resuelve:

1. Un hijo puede ser **`None`**: un agregado sin guarda derecha tiene `right_guard = None`.
2. Un hijo puede ser **un nodo o una secuencia**. `head` es un nodo y `body` una secuencia. `isinstance(child, AST)` los distingue.
3. Una secuencia vacía no da problemas: el `for` simplemente no itera.

Con `walk`, recoger todas las variables de una regla es una línea:

```python
names = {n.name for n in walk(rule) if n.ast_type == ASTType.Variable}
```

La variable anónima `_` aparece como un `Variable` más, con `name == '_'`. Cada aparición de `_` es una variable distinta para el grounder, así que en un análisis de variables casi siempre querrás descartarla.

Cuando el recorrido necesita **contexto** (por ejemplo, saber si estás en la cabeza o en el cuerpo), un generador plano no basta. Escribe una función recursiva que reciba ese contexto como parámetro y lo cambie al cruzar ciertos nodos, como `ConditionalLiteral` dentro de una cabeza. Es la técnica de la tarea 3.

## Errores frecuentes

| síntoma | causa |
|---|---|
| `AttributeError` al hacer `stm.head` | el callback también recibe `Program`, `Comment`, `ShowSignature`… |
| siempre sobra una sentencia | el `#program base.` implícito |
| encuentras predicados que no existen | recorres todos los `Function`, incluidos los términos |
| faltan átomos con negación clásica | `-p` es un `UnaryOperation`, no un `Function` |
| `AttributeError: no attribute: location` | pediste la ubicación de un `SymbolicAtom` |
| `TypeError` al recorrer | trataste una `ASTSequence` como nodo o no comprobaste `None` |
| el texto de `str()` no coincide con el original | la normalización de `str()`: `;`, `#false`, guardas a la izquierda |

## Para seguir

- Referencia de `clingo.ast`: <https://potassco.org/clingo/python-api/5.8/clingo/ast.html>
- La lista completa de tipos de nodo y sus atributos está en la documentación de `ASTType` en esa misma página. Merece la pena leerla entera una vez.
- Experimento: escribe una función que imprima un nodo con sangría, mostrando `ast_type`, los atributos que no son hijos y luego sus hijos. Pásale reglas con agregados, disyunciones y pools, y compara lo que ves con las tablas de esta introducción.
