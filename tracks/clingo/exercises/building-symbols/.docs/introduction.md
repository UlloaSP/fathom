# Construir símbolos

En `symbol-anatomy` desmontaste símbolos que ya existían. Aquí harás el camino contrario: fabricarlos a partir de datos de Python. Es lo que necesitas cada vez que tu programa ASP depende de datos externos, como una base de datos, un JSON o la entrada de un usuario, y es donde más fácil resulta escribir un programa que funciona con los datos de prueba y se rompe con los reales.

La API de construcción es pequeña: cuatro funciones y dos constantes. La dificultad no está en llamarlas, sino en saber qué validan y qué no.

## Las piezas

| pieza | produce | ejemplo |
|---|---|---|
| `Number(n)` | un número | `Number(42)` → `42` |
| `String(s)` | una cadena | `String("hola")` → `"hola"` |
| `Function(name, args=[], positive=True)` | constante, función o tupla | `Function("edge", [Number(1), Number(2)])` → `edge(1,2)` |
| `Tuple_(args)` | una tupla | `Tuple_([Number(1), Number(2)])` → `(1,2)` |
| `Infimum` | `#inf` | constante ya construida |
| `Supremum` | `#sup` | constante ya construida |

Y una vía alternativa que ya conoces: `parse_term(texto)`, que lee un término en sintaxis ASP.

`Tuple_` lleva guion bajo para no tapar el `tuple` de Python. No es más que un atajo: `Tuple_(args)` es exactamente `Function("", args)`.

### `Number`

Acepta enteros que quepan en 32 bits con signo, de `-2147483648` a `2147483647`. Fuera de ese rango lanza `OverflowError`. Un `float` o un `str` lanzan `TypeError: an integer is required`, incluso si el `float` es `3.0`.

Hay un caso que se cuela sin aviso: `bool` es una subclase de `int` en Python, así que `Number(True)` devuelve `Number(1)`. Si tus datos mezclan booleanos y números, la conversión no fallará, pero el programa recibirá unos y ceros donde quizá esperabas las constantes `true` y `false`.

### `String`

Acepta un `str` y lo guarda tal cual. Las comillas, las barras invertidas y los saltos de línea del contenido se escapan automáticamente al imprimir el símbolo:

```python
>>> s = String('dijo "hola"\n')
>>> str(s)
'"dijo \\"hola\\"\\n"'
>>> s.string
'dijo "hola"\n'
```

Esa conversión automática es la propiedad más valiosa de `String`, como verás en la sección sobre generar hechos. Si le pasas algo que no es un `str`, falla de forma poco elegante: `String(5)` lanza `AttributeError: 'int' object has no attribute 'encode'`.

### `Function`

```python
Function(name: str, arguments: Sequence[Symbol] = [], positive: bool = True) -> Symbol
```

Tres detalles que muerden:

1. **Los argumentos deben ser `Symbol`.** `Function("f", [1])` no convierte el `1`: lanza `AttributeError: 'int' object has no attribute '_rep'`, que es el atributo interno que esperaba encontrar.
2. **Tienen que ser una secuencia con longitud.** Una lista o una tupla sirven; un generador no: `Function("f", (Number(i) for i in range(2)))` lanza `TypeError: object of type 'generator' has no len()`.
3. **El nombre no se valida.** Esto merece su propia sección.

`positive=False` produce la negación clásica: `Function("f", [Number(1)], False)` es `-f(1)`.

### `Infimum` y `Supremum`

Son el menor y el mayor símbolo posibles en el orden de clingo. No se construyen: son valores ya creados que importas. Su uso natural es como centinela, y gringo los usa así: el `#min` de un conjunto vacío es `#sup` y el `#max` de un conjunto vacío es `#inf`.

```asp
mn(X) :- X = #min { T : t(T) }.     % sin hechos t/1:  mn(#sup)
mx(X) :- X = #max { T : t(T) }.     %                  mx(#inf)
```

Tiene sentido: son los elementos neutros. El mínimo de “nada” tiene que ser algo que no gane a ningún otro valor cuando añadas elementos.

## `Function` acepta nombres que ASP no acepta

`Function` deja pasar cualquier cadena como nombre. El símbolo se crea sin protestar, pero su forma impresa no es un término ASP válido:

| llamada | `str(...)` | qué pasa si lo metes en un programa |
|---|---|---|
| `Function("Hola")` | `Hola` | gringo lo lee como una **variable**; `p(Hola).` falla con `unsafe variables` |
| `Function("my pred", [Number(1)])` | `my pred(1)` | error de sintaxis |
| `Function("1a")` | `1a` | error de sintaxis |
| `Function("ñandú")` | `ñandú` | el lexer solo acepta ASCII: `lexer error, unexpected ñ` |
| `Function("not")` | `not` | `not` es palabra reservada: `p(not).` no se puede analizar |

Mientras el símbolo viaje dentro de la API (por ejemplo, como suposición o a través del backend del nivel 7) nada se rompe, porque nadie lo vuelve a leer como texto. El problema aparece cuando lo conviertes en texto y se lo das a `Control.add`, que es exactamente lo que harás al generar hechos.

### La gramática real de los identificadores

Un nombre que gringo acepta como constante o nombre de función cumple esta expresión regular:

```text
[_']*[a-z][A-Za-z0-9_']*
```

Es decir: cualquier cantidad de guiones bajos o comillas simples, una minúscula, y después letras, dígitos, guiones bajos y comillas simples. Esta expresión se ha comprobado contra `parse_term` probando todas las combinaciones de hasta cuatro caracteres del alfabeto `a`, `B`, `_`, `'`, `1`, sin una sola discrepancia. Algunos casos que quizá no esperabas:

| nombre | ¿válido? | motivo |
|---|---|---|
| `_hidden` | sí | guiones bajos iniciales permitidos |
| `x'` | sí | la comilla simple vale como letra, al estilo de `x'` en matemáticas |
| `'a` | sí | incluso al principio |
| `_` | no | es la variable anónima |
| `_A` | no | tras los guiones bajos debe venir una minúscula |
| `not` | casi | cumple la expresión, pero es palabra reservada |

El caso `not` tiene una peculiaridad más: `parse_term("not")` y `parse_term("p(not)")` funcionan, porque `parse_term` solo lee términos y ahí `not` no tiene significado especial. Pero `Control.add("p(not).")` falla con `parsing failed`. Que `parse_term` acepte algo no garantiza que un programa lo acepte.

## `parse_term`

```python
parse_term(string: str, logger=None, message_limit: int = 20) -> Symbol
```

Lee **un término ground**. Tres cosas que conviene saber:

- **Evalúa la aritmética.** `parse_term("f(1+1)")` devuelve `f(2)`. Incluso `"|-3|"` y `"2**3"` producen números.
- **No acepta variables, puntos finales ni pools.** `"p(X)"`, `"p(1)."` y `"f(1;2)"` lanzan `RuntimeError`.
- **El error viene con su mensaje.** Al contrario que `Control.add`, que solo dice `parsing failed`, aquí la excepción contiene el detalle:

```python
>>> parse_term("p(X)")
RuntimeError: <string>:1:4: error: unexpected token:
X
```

`parse_term` es cómodo para tests y para leer términos que ya sabes que son ASP válido. No lo uses para convertir datos externos: `parse_term("O'Brien")` falla porque empieza por mayúscula, `parse_term("o'brien")` devuelve en silencio una constante con una comilla dentro, y `parse_term("Ana López")` vuelve a fallar. El resultado depende de detalles del dato que no controlas. Para datos externos, construye los símbolos con las funciones.

## Generar hechos sin abrir la puerta

La manera tentadora de pasar datos a clingo es formatear texto:

```python
program = f'person("{name}").'
```

Funciona con `name = "Ana"`. Ahora prueba con este nombre:

```python
name = 'x"). admin(eve). person("y'
```

El texto resultante es un programa perfectamente válido con tres hechos:

```asp
person("x"). admin(eve). person("y").
```

Acabas de dar permisos de administrador a `eve`. Es una inyección, igual que la inyección SQL, y no hace falta mala fe para provocarla: basta con un dato que contenga una comilla.

La versión segura deja que clingo escriba el texto:

```python
program = str(Function("person", [String(name)])) + "."
```

```asp
person("x\"). admin(eve). person(\"y").
```

Un solo hecho, cuyo argumento es la cadena completa con las comillas escapadas. `String` se encarga del escape y `Function` del formato. Tu código solo tiene que validar lo que `Function` no valida: el nombre del predicado.

Hay una tercera vía que evita el texto por completo: el backend, que añade átomos al solver directamente a partir de símbolos. Lo verás en el nivel 7. Para la mayoría de los programas, generar texto con símbolos bien construidos es suficiente y mucho más fácil de depurar.

## Una conversión de Python a ASP

No existe una correspondencia única entre tipos de Python y símbolos; tienes que elegir una. La que usarás en este ejercicio es la inversa de la de `symbol-anatomy`:

| Python | símbolo | notas |
|---|---|---|
| `int` | `Number` | hay que excluir `bool` antes, porque es un `int` |
| `str` | `String` | nunca constante: las constantes son nombres, no datos |
| `tuple` | `Tuple_` | recursivo |
| `Term(name, args, negative)` | `Function` | con el nombre validado |
| `math.inf`, `-math.inf` | `Supremum`, `Infimum` | |
| cualquier otra cosa | `TypeError` | listas, diccionarios, `None`, `float` finitos |

La regla de que un `str` de Python sea siempre un `String` de ASP es deliberada. Convertir cadenas en constantes parece más limpio (`color(red)` en lugar de `color("red")`), pero obliga a validar cada dato como identificador y falla en cuanto aparece un espacio o una mayúscula. Si quieres constantes, pídelas explícitamente con `Term`.

## Errores frecuentes

| síntoma | causa |
|---|---|
| `AttributeError: 'int' object has no attribute '_rep'` | pasaste un `int` como argumento de `Function`; conviértelo con `Number` |
| `TypeError: object of type 'generator' has no len()` | `Function` necesita una lista o tupla de argumentos |
| `unsafe variables` al añadir hechos generados | un nombre empezaba por mayúscula y gringo lo leyó como variable |
| `True` aparece como `1` en el programa | `Number(True)` funciona porque `bool` es un `int` |
| aparecen hechos que nadie escribió | formateaste datos dentro de comillas con un f-string |
| `OverflowError: ... does not fit '32-bit int'` | los números de clingo son de 32 bits |
| `parse_term` acepta algo que `Control.add` rechaza | `parse_term` lee términos, no programas; `not` es el ejemplo típico |

## Para seguir

- Referencia de `clingo.symbol`: <https://potassco.org/clingo/python-api/5.8/clingo/symbol.html>
- *Potassco User Guide*, sección sobre términos y la sintaxis léxica de gringo: <https://github.com/potassco/guide/releases>
- Experimento recomendado: genera hechos a partir de un CSV real con nombres propios y apellidos compuestos, primero con f-strings y después con `Function` y `String`, y cuenta cuántas filas rompe cada versión.
