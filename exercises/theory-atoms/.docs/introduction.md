# Átomos de teoría

El lenguaje de clingo tiene una puerta de extensión: los **átomos de teoría**, los que empiezan por `&`. Con ellos puedes escribir dentro de un programa ASP cosas que ASP no sabe expresar de forma natural:

```asp
&sum { 3*x(a); 5*x(b); 4*x(c) } <= 8.        % restricción lineal sobre enteros
&diff { start(b) - start(a) } <= -3.          % lógica de diferencias
```

Así funcionan sistemas como **clingcon** (restricciones sobre enteros), **clingo-dl** (lógica de diferencias) o **clingo-lpx** (programación lineal). Todos son clingo más dos piezas: una gramática que define la sintaxis de esos átomos y un propagador que les da significado.

Este ejercicio trata de la primera pieza y de cómo leer desde Python lo que el grounder produce con ella. La segunda pieza, el propagador, llega en el nivel 10. Al final del ejercicio verás por qué la necesitas: sin ella, clingo entiende la sintaxis pero ignora por completo lo que significa.

## Una gramática dentro del programa

Antes de usar `&sum`, hay que declararlo con `#theory`:

```asp
#theory lin {
    term     { + : 1, binary, left;
               - : 1, binary, left;
               * : 2, binary, left;
               - : 3, unary };
    constant { - : 0, unary };
    &sum/0 : term, {<=, =, >=, <, >, !=}, constant, any
}.
```

La declaración tiene dos tipos de piezas.

### Definiciones de términos

`term { ... }` y `constant { ... }` definen **tipos de término de teoría**: qué operadores pueden aparecer y cómo se agrupan. Cada operador lleva tres datos:

```text
  *  :  2  ,  binary  ,  left
  │     │     │          └── asociatividad (solo binarios): left o right
  │     │     └── aridad: unary o binary
  │     └── prioridad: mayor número = se agrupa antes
  └── símbolo del operador
```

La prioridad funciona como en matemáticas: con `+` en 1 y `*` en 2, `2+3*4` se agrupa como `2+(3*4)`. Si das a los dos la **misma** prioridad, la asociatividad decide y el resultado deja de ser el que esperas:

```text
  + : 2, binary, left;  * : 2, binary, left     →   1+2*3  se lee  ((1+2)*3)
  + : 2, binary, left;  * : 3, binary, left     →   1+2*3  se lee  (1+(2*3))
```

No hay error ni aviso: el árbol es simplemente otro. Comprueba siempre la prioridad relativa de tus operadores con un ejemplo.

La asociatividad importa en operadores no conmutativos. Con `- : 1, binary, left`, `10-3-2` es `((10-3)-2) = 5`. Con `^ : 3, binary, right`, `2^3^2` es `(2^(3^2))`.

### El menos unario no es opcional

Un detalle que sorprende: si tu tipo de término no define `-` unario, **no puedes escribir `-2`**:

```text
error: missing definition for operator:
  -
```

Dentro de un átomo de teoría, `-2` no es un número negativo: es el operador `-` aplicado al número `2`. Y hay algo todavía más sutil: si un número negativo llega por el grounding, por ejemplo con `w(-3)` y `&sum { W : w(W) }`, el término resultante **también** es `-` aplicado a `3`, aunque tu gramática no defina ese operador. Cualquier código que evalúe términos de teoría debe tratar el `-` unario.

### Definiciones de átomos

```text
  &sum/0  :  term  ,  {<=, =, >=, <, >, !=}  ,  constant  ,  any
  │          │        │                         │             └── dónde puede aparecer
  │          │        │                         └── tipo del término de la guarda
  │          │        └── operadores permitidos en la guarda
  │          └── tipo de los términos de los elementos
  └── nombre y aridad (&sum/0 no lleva argumentos; &cost/1 lleva uno: &cost(5){...})
```

La guarda es opcional. `&show/0 : term, directive` define un átomo sin ella.

El último campo, la **ocurrencia**, restringe dónde puede escribirse el átomo:

| ocurrencia | dónde | uso típico |
|---|---|---|
| `head` | solo en cabezas | definir algo cuando el cuerpo se cumple |
| `body` | solo en cuerpos | condiciones que el propagador evalúa |
| `any` | en cualquiera de los dos | restricciones como `&sum` |
| `directive` | solo como hecho, sin cuerpo | configuración: `&option{ ... }.` |

Si lo incumples, el grounding falla. El mensaje para un átomo `head` usado en un cuerpo es, literalmente, `theory body atom used in head`, que parece decir lo contrario de lo que pasa. Para un átomo `directive` en un cuerpo, `theory directive used in body`. Un átomo sin definición da `no definition found for theory atom`, y un operador de guarda no declarado, `unexpected operator`.

## La forma de un átomo de teoría

```text
  &sum { W,I : take(I), item(I,W) ; -2 } <= 8
   │     └──────────┬────────────┘   │    │  │
   │            elemento 1      elemento 2 │  └── término de la guarda
   │     (términos : condición)            └── operador de la guarda
   └── nombre (puede llevar argumentos)
```

Cada **elemento** es una tupla de términos seguida, opcionalmente, de una condición. Los términos usan la gramática del tipo indicado en la definición (`term`); la condición es un cuerpo ASP normal.

## Qué hace el grounder con ellos

El grounder trata los átomos de teoría con cuidado, pero no los evalúa:

- **Sustituye las variables** de los elementos por todas las combinaciones que hacen cierta la condición. `W*x(I) : take(I), item(I,W)` se convierte en `3*x(a) : take(a)`, `5*x(b) : take(b)`…
- **Simplifica las condiciones**. Los átomos que son hechos desaparecen: de `take(I), item(I,W)` solo queda `take(a)`, porque `item(a,3)` ya es seguro. Si toda la condición es segura, queda vacía.
- **No calcula nada.** `2+3` sigue siendo el término `2+3`, y `1..4` sigue siendo el término `1..4`, no cuatro valores. La aritmética de un término de teoría es asunto de quien lo lea.
- **No fusiona elementos.** En un `#sum` normal, dos elementos con la misma tupla cuentan una sola vez. En un átomo de teoría, `3 : take(a)` y `3 : take(b)` llegan como dos elementos separados. Si tu teoría necesita la semántica de conjunto, incluye un identificador en la tupla (`W,I : ...`), como hacen los ejemplos de este ejercicio.

## Leer los átomos desde Python

Después de `ground`, `ctl.theory_atoms` recorre los átomos de teoría. Es un generador: cada acceso a la propiedad empieza un recorrido nuevo.

```python
ctl = clingo.Control()
ctl.add(THEORY + "item(a,3). item(b,5). { take(I) } :- item(I,_). "
                 "&sum { W,I : take(I), item(I,W) } <= 6.")
ctl.ground()

for atom in ctl.theory_atoms:
    print(atom)                      # &sum{3,a: take(a);5,b: take(b)}<=6
    print(atom.term.name)            # sum
    op, bound = atom.guard           # ('<=', TheoryTerm 6)
    for el in atom.elements:
        print(el.terms, el.condition)
```

Las tres clases que intervienen:

| clase | atributo | qué contiene |
|---|---|---|
| `TheoryAtom` | `term` | el nombre como `TheoryTerm`: `Symbol` para `&sum`, `Function` para `&cost(5)` |
| | `elements` | lista de `TheoryElement` |
| | `guard` | `None` o una tupla `(operador: str, término: TheoryTerm)` |
| | `literal` | el literal de programa del átomo; `0` para las directivas |
| `TheoryElement` | `terms` | lista de `TheoryTerm`, la tupla del elemento |
| | `condition` | lista de literales de programa (enteros, negativos para `not`) |
| | `condition_id` | un literal que representa la condición entera; `0` si está vacía |
| `TheoryTerm` | `type` | un `TheoryTermType` |
| | `name` | para `Function` y `Symbol` |
| | `number` | para `Number` |
| | `arguments` | para `Function`, `Tuple`, `List` y `Set` |

`atom.term.name` funciona en los dos casos (`sum` y `cost(5)` tienen `name`), pero `atom.term.type` cambia. No compares el tipo si solo te interesa el nombre.

### Los seis tipos de término

| `TheoryTermType` | ejemplo | campos útiles |
|---|---|---|
| `Number` | `3` | `number` |
| `Symbol` | `x`, `"s"` | `name` (con las comillas incluidas en las cadenas: `'"s"'`) |
| `Function` | `f(a,2)`, `2*x` | `name` (`'f'`, `'*'`), `arguments` |
| `Tuple` | `(1,b)` | `arguments` |
| `List` | `[1,a]` | `arguments` |
| `Set` | `{2,b}` | `arguments` |

Los operadores son funciones cuyo nombre es el símbolo: `2*x(a)+1` es un `Function` llamado `'+'` cuyo primer argumento es un `Function` llamado `'*'`. `str()` de un término añade paréntesis alrededor de cada operación (`((2*x(a))+1)`), así que es una buena manera de comprobar cómo se ha agrupado.

## De literales a átomos

`condition` y `literal` son **literales de programa**: los mismos enteros que usa `SymbolicAtom.literal`, que conociste en `symbolic-atoms`. Para escribir la condición como texto, construye un índice inverso:

```python
names = {sa.literal: str(sa.symbol) for sa in ctl.symbolic_atoms}
text = [names[l] if l > 0 else f"not {names[-l]}" for l in el.condition]
```

En un modelo, `model.is_true(literal)` dice si un literal de programa es verdadero, así que puedes comprobar si un átomo de teoría está activo (`model.is_true(atom.literal)`) y qué elementos cuentan. Para un literal negativo, comprueba el positivo y niégalo.

## Viven poco, y morir mal es fácil

Los objetos `TheoryAtom`, `TheoryElement` y `TheoryTerm` son vistas sobre memoria interna del `Control`, igual que el `Model` de `hello-control`. Tienen tres límites, comprobados con clingo 5.8, y los tres terminan en un fallo de segmentación, no en una excepción:

1. **`solve` los invalida.** Después de llamar a `solve`, `ctl.theory_atoms` aparece vacío, y cualquier objeto que guardaras de antes tumba el proceso al usarlo, sea **durante** el `on_model` o **después** de terminar la búsqueda.
2. **Mueren con su `Control`.** Si la función que creó el `Control` devuelve los átomos y el `Control` se recolecta, usarlos tumba el proceso.
3. **El siguiente grounding solo muestra lo nuevo.** En resolución multi-shot, tras otro `ground`, `theory_atoms` contiene solo los átomos de esa llamada.

La regla práctica es la misma que con los modelos: **entre `ground` y `solve`, copia a estructuras de Python todo lo que necesites**. Cadenas, números, listas de literales. Luego resuelve. El otro momento en que puedes leer los átomos de teoría es el `init` de un propagador, que es justo para lo que existen.

## clingo no sabe qué significa `&sum`

Este es el punto central del ejercicio. Resuelve el programa de la mochila de los tests:

```asp
item(a,3). item(b,5). item(c,4).
{ take(I) } :- item(I,_).
&sum { W,I : take(I), item(I,W) } <= 8.
```

Obtienes **los ocho** subconjuntos, incluido el que lo coge todo y pesa 12. clingo ha entendido la sintaxis, ha instanciado el átomo y le ha dado un literal, pero no tiene ni idea de qué es una suma. Para el solver, un átomo de teoría es un átomo más:

- En una **cabeza**, como un hecho o como cabeza de regla, el átomo es verdadero cuando su cuerpo lo es. Nada lo obliga a cumplir su significado.
- En un **cuerpo**, el átomo no tiene reglas que lo definan, y el solver puede ponerlo a verdadero o a falso libremente. `b :- &sum{ 1 : a } <= 0.` produce modelos con `b` y sin `b` sea cual sea `a`.

Quien da significado a la teoría es un **propagador**: código que observa los literales de los átomos de teoría durante la búsqueda y añade cláusulas cuando una asignación incumple lo que dicen. Es lo que harás en el nivel 10. En la tarea 4 vas a hacer algo más modesto pero muy instructivo: comprobar la teoría **después** de cada modelo. Es un *checker*, no un propagador: puede decirte qué modelos son incorrectos, pero no puede impedir que el solver los genere.

## `symbols(theory=True)` no devuelve átomos de teoría

El nombre engaña. En `Model.symbols`, el indicador `theory=True` selecciona los símbolos que un propagador o tu código añadieron con `Model.extend`, no los átomos `&...`:

```python
def on_model(model):
    model.extend([clingo.Function("ext", [clingo.Number(1)])])
    model.symbols(theory=True)       # [ext(1)]
    model.symbols(shown=True)        # no incluye ext(1)
```

Los sistemas como clingo-dl usan `extend` para añadir al modelo los valores que calculan (por ejemplo, `dl(start(a), 0)`), y la aplicación de clingo los imprime junto al resto. Sin `extend`, `symbols(theory=True)` devuelve una lista vacía aunque el programa esté lleno de átomos `&sum`.

## En el AST

Si analizas un programa con `clingo.ast.parse_string`, la declaración `#theory` llega como un nodo `TheoryDefinition`, y cada átomo `&...` como un `TheoryAtom` con sus `elements` y su `guard`. Los términos con operadores todavía no están estructurados según la gramática: `2+3` aparece como un `TheoryUnparsedTerm`, porque las prioridades y asociatividades se aplican más tarde, al instanciar. Fíjate también en que, en una cabeza, el `TheoryAtom` es directamente la cabeza de la regla, sin un `Literal` alrededor. Es un detalle a tener en cuenta si escribes transformadores que tocan átomos de teoría.

## Errores frecuentes

| síntoma | causa |
|---|---|
| `missing definition for operator: -` | falta el `-` unario en el tipo de término, aunque solo escribas `-2` |
| `1+2*3` se agrupa como `(1+2)*3` | `+` y `*` con la misma prioridad |
| `theory body atom used in head` | usaste en un cuerpo un átomo declarado como `head` |
| `ctl.theory_atoms` está vacío | ya llamaste a `solve`, o es un grounding posterior sin átomos nuevos |
| el proceso muere sin traza | usaste un `TheoryAtom` después de `solve` o después de perder el `Control` |
| los modelos incumplen `&sum` | normal: sin propagador, clingo no interpreta la teoría |
| el evaluador falla con números negativos | los negativos son `-` unario aplicado a un número, también los que vienen del grounding |
| `symbols(theory=True)` vacío | ese indicador es para `Model.extend`, no para los átomos `&` |

## Para seguir

- Referencia de `clingo.theory_atoms`: <https://potassco.org/clingo/python-api/5.8/clingo/theory_atoms.html>
- *Potassco User Guide*, la sección sobre átomos de teoría, con la gramática completa de `#theory`: <https://github.com/potassco/guide/releases>
- clingo-dl y clingcon son buenos ejemplos de gramáticas reales: <https://potassco.org/labs/>
- Experimento: cambia en el programa de la mochila `W,I : ...` por `W : ...` y pon dos objetos con el mismo peso. Comprueba con `read_constraints` que llegan dos elementos con la misma tupla y condiciones distintas, y compáralo con lo que haría un `#sum` normal. Después decide qué semántica querrías para tu `&sum`.
