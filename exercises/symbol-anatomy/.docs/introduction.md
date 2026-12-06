# Anatomía de un símbolo

Todo lo que clingo te devuelve sobre un modelo (átomos, términos, argumentos) llega como `clingo.Symbol`. Hasta ahora lo convertías en cadena con `str` y seguías adelante. Eso basta para imprimir, pero no para trabajar: para saber que `edge(1,2)` tiene dos argumentos y que el segundo es el número 2 tienes que abrir el símbolo.

Este ejercicio lo abre del todo: qué tipos de símbolo existen, qué atributos tiene cada uno, cómo se representan por dentro y en qué orden los coloca clingo. Ese orden tiene más sorpresas de las que parece.

## Un valor, no un objeto

Un `Symbol` de Python es una envoltura mínima alrededor de un entero de 64 bits:

```python
>>> from clingo import Number, Function
>>> Number(1)._rep
281474976710657
>>> Function("f", [Number(1)])._rep
1409824582891440
>>> Function("f", [Number(1)])._rep
1409824582891440
```

Ese entero es el símbolo tal como lo maneja libclingo:

- Los **números** van codificados dentro de los propios 64 bits. No hay memoria detrás.
- Las **cadenas** y las **funciones** se *internan*: se guardan una sola vez en una tabla global de libclingo, y el entero las identifica dentro de ella. Por eso dos llamadas a `Function("f", [Number(1)])` producen el mismo `_rep`.

Dos consecuencias prácticas:

1. **Los símbolos no pertenecen a ningún `Control`.** La tabla es del proceso. Puedes sacar símbolos de un modelo, destruir el `Control` y seguir usándolos sin problema. Esto es lo que los hace seguros fuera de `on_model`, al contrario que el `Model`.
2. **Comparar dos símbolos es barato.** La igualdad compara identidades en la tabla, no recorre estructuras. Los símbolos son buenas claves de diccionario.

La clase `Symbol` no tiene constructor público. Se crean con las funciones `Number`, `String`, `Function` y `Tuple_`, con las constantes `Infimum` y `Supremum`, o leyendo texto con `parse_term`. El siguiente ejercicio, `building-symbols`, trata la construcción a fondo. Aquí usarás sobre todo `parse_term` para obtener símbolos a partir de texto ASP:

```python
>>> from clingo import parse_term
>>> parse_term('edge(1,"b")')
Function('edge', [Number(1), String('b')], True)
```

## Cinco tipos y tres formas de función

`symbol.type` devuelve un valor de la enumeración `clingo.SymbolType`:

| `SymbolType` | valor | ejemplos en ASP |
|---|---|---|
| `Infimum` | 0 | `#inf` |
| `Number` | 1 | `42`, `-7` |
| `String` | 4 | `"hola"` |
| `Function` | 5 | `a`, `f(1)`, `(1,2)`, `-g(x)` |
| `Supremum` | 7 | `#sup` |

Los huecos en la numeración (2, 3 y 6) corresponden a categorías internas del grounder que la API no expone. Una de ellas reaparece cuando hablemos del orden.

El tipo `Function` agrupa tres formas distintas que conviene separar:

| forma | `name` | `arguments` | ejemplo |
|---|---|---|---|
| constante | no vacío | vacío | `a`, `rojo` |
| función | no vacío | no vacío | `f(1)`, `edge(1,2)` |
| tupla | `""` | cualquiera | `(1,2)`, `(1,)`, `()` |

Una constante es una función sin argumentos, y una tupla es una función sin nombre. Por eso no existe `SymbolType.Tuple`: para reconocer una tupla miras si `name` está vacío.

Cuidado con los paréntesis. `(1)` no es una tupla de un elemento, sino el número 1 entre paréntesis de agrupación. La tupla de un elemento se escribe `(1,)`, como en Python. Y una coma final no cambia nada: `(1,2,)` es el mismo símbolo que `(1,2)`.

## Qué atributos tiene cada tipo

`Symbol` expone siempre los mismos atributos, pero cada uno solo tiene sentido para ciertos tipos:

| atributo | válido para | devuelve |
|---|---|---|
| `type` | todos | un `SymbolType` |
| `number` | `Number` | `int` |
| `string` | `String` | `str`, sin comillas ni escapes |
| `name` | `Function` | `str` (vacío en tuplas) |
| `arguments` | `Function` | `list[Symbol]` |
| `positive`, `negative` | `Function` | `bool` |

Pedir un atributo que no corresponde no devuelve `None` ni lanza `AttributeError`. Lanza un `RuntimeError` con un mensaje poco informativo:

```python
>>> Number(5).name
RuntimeError: unexpected
>>> Function("a").number
RuntimeError: unexpected
```

Así que el patrón correcto es preguntar primero por `type` y después leer el atributo adecuado. Encadenar `try`/`except` funciona, pero oculta errores reales.

`Infimum` y `Supremum` no tienen ningún atributo útil salvo `type`.

### Funciones negativas

En ASP puedes escribir `-f(1)`: es la negación clásica, y produce un símbolo distinto de `f(1)`. En la API aparece en el tercer parámetro de `Function` y en los atributos `positive` y `negative`:

```python
>>> s = parse_term("-f(1)")
>>> s
Function('f', [Number(1)], False)
>>> s.name, s.positive, s.negative
('f', False, True)
```

El nombre sigue siendo `f`: el signo no forma parte del nombre. Si reconstruyes un término a partir de `name` y `arguments` y te olvidas de `negative`, convertirás `-f(1)` en `f(1)` sin darte cuenta.

Con los números es distinto. `-5` es simplemente `Number(-5)`: un número negativo, no un número con signo de negación clásica. `positive` y `negative` no existen para números.

### `match`, el atajo para firmas

Comprobar a mano si un símbolo es `edge/2` exige tres condiciones (tipo, nombre, aridad). `match` lo hace de una vez:

```python
>>> parse_term("edge(1,2)").match("edge", 2)
True
>>> parse_term("-edge(1,2)").match("edge", 2)
False
>>> parse_term("-edge(1,2)").match("edge", 2, False)
True
```

El tercer parámetro, `positive`, vale `True` por defecto, así que `match` no reconoce las versiones negativas si no se lo pides.

## Igualdad y hash

`Symbol` define `__eq__` y `__hash__` sobre la tabla de libclingo. Lo que importa es el símbolo, no cómo lo escribiste:

```python
>>> parse_term("f(1+1)") == parse_term("f(2)")
True
>>> Number(1) is Number(1)
False          # dos envolturas de Python distintas...
>>> Number(1) == Number(1)
True           # ...para el mismo símbolo
```

`parse_term` evalúa la aritmética al leer: `f(1+1)`, `f(4/2)` y `f(2)` son el mismo símbolo, y `str` los imprime los tres como `f(2)`. En cambio, `a`, `"a"`, `-a` y `(a,)` son cuatro símbolos diferentes, aunque se parezcan.

Un símbolo nunca es igual a un valor de Python:

```python
>>> Number(1) == 1
False
>>> Number(1) < 1
TypeError: '<' not supported between instances of 'Symbol' and 'int'
```

`__eq__` devuelve `NotImplemented` cuando el otro operando no es un `Symbol`, y Python acaba respondiendo `False`. Si comparas un número de un modelo con un entero, compara `symbol.number == 1` o `symbol == Number(1)`.

## El orden de clingo

Los símbolos se pueden ordenar con `<` y con `sorted`. El orden es total (cualesquiera dos símbolos distintos son comparables) y coincide con el que usa gringo internamente, por ejemplo en `#min` y `#max` o en las comparaciones `X < Y` entre términos. Pero no es el orden que adivinarías.

Esta es una cadena real, obtenida ordenando símbolos con clingo 5.8:

```text
#inf < -3 < 2 < 10
     < () < a < b
     < -a < -b
     < "a" < "b"
     < (1,) < a(1) < b(0) < f(-1) < f(1) < f(a) < f("x") < f(f(1)) < g(1)
     < (1,2) < f(1,1) < f(2,3) < g(1,1)
     < f(1,2,3)
     < -f(1) < -g(1) < -(1,2) < -f(1,1)
     < #sup
```

Leída por bloques:

1. `#inf` va antes que todo y `#sup` después de todo. Para eso existen.
2. Los **números**, por valor.
3. Las **constantes positivas**, por nombre. La tupla vacía `()` cuenta aquí, como constante de nombre vacío.
4. Las **constantes negativas**.
5. Las **cadenas**, por contenido.
6. Las **funciones y tuplas positivas**, primero por aridad, después por nombre y por último argumento a argumento. Una tupla es una función de nombre `""`, así que va primera entre las de su aridad.
7. Las **funciones negativas**, con el mismo criterio.

Lo sorprendente es el bloque 5: **las cadenas quedan entre las constantes y las funciones**. Aunque la API diga que `a` y `f(1)` son ambas `SymbolType.Function`, gringo trata las constantes como una categoría propia que ordena antes que las cadenas. Esa categoría es uno de los huecos de la numeración de `SymbolType`.

La segunda sorpresa es la aridad. `z(1) < a(1,1)` porque una función de un argumento va siempre antes que una de dos, sin importar el nombre. Si ordenas átomos de un modelo esperando un orden alfabético, este es el origen de la confusión.

Comparado con ordenar las cadenas de `str(...)`:

| entrada | `sorted` sobre `Symbol` | `sorted` sobre `str` |
|---|---|---|
| `10`, `9` | `9`, `10` | `"10"`, `"9"` |
| `f(0)`, `"a"`, `b` | `b`, `"a"`, `f(0)` | `"a"`, `b`, `f(0)` (por la comilla) |
| `a(1,1)`, `z(1)` | `z(1)`, `a(1,1)` | `a(1,1)`, `z(1)` |

Ninguno es “el correcto”: depende de para qué ordenes. En los tests de `hello-control` el orden por cadena bastaba porque solo buscabas una forma canónica. Si necesitas el mismo orden que usaría gringo, ordena los `Symbol`.

## De símbolo a Python

Convertir un símbolo en un valor de Python es un recorrido recursivo sobre `type` y `arguments`. La traducción natural para los casos simples es directa:

| símbolo | Python |
|---|---|
| `Number` | `int` (`symbol.number`) |
| `String` | `str` (`symbol.string`) |
| tupla | `tuple` con los argumentos convertidos |
| `#inf`, `#sup` | `-math.inf`, `math.inf` |

Las constantes y funciones son el caso delicado. La tentación es convertir la constante `a` en la cadena `"a"`, pero entonces chocas con el símbolo `String("a")`, que también se convertiría en `"a"`. Perderías una distinción que el programa sí hace. Por eso en este ejercicio usarás una tupla con nombre, `Term(name, args, negative)`, que conserva las tres piezas que definen una función.

Un detalle de rango: los números de clingo son enteros con signo de 32 bits. `Number(2**31)` lanza `OverflowError: integer 2147483648 does not fit '32-bit int'`. Al ir de símbolo a Python no hay problema, pero a la vuelta sí puede haberlo.

## `str` y el camino de vuelta

`str(symbol)` produce la forma en sintaxis ASP. Para los símbolos que vienen de un programa, `parse_term(str(s)) == s` siempre se cumple. Las cadenas se escriben con comillas y con `"`, `\` y el salto de línea escapados:

```python
>>> s = String('dijo "hola"\n')
>>> str(s)
'"dijo \\"hola\\"\\n"'
>>> s.string
'dijo "hola"\n'
```

`string` te da el contenido original y `str` la representación en ASP. Confundirlos produce comillas dobles por partida doble en tu salida.

## Errores frecuentes

| síntoma | causa |
|---|---|
| `RuntimeError: unexpected` | leíste un atributo que no corresponde al tipo, como `name` de un número |
| `-f(1)` se convierte en `f(1)` | ignoraste `negative` al reconstruir la función |
| una tupla se trata como función | no comprobaste si `name` es `""` |
| `(1)` se trata como tupla | los paréntesis sin coma solo agrupan |
| `symbol == 1` siempre falso | un `Symbol` nunca es igual a un `int`; usa `symbol.number` |
| `sorted` deja `z(1)` antes que `a(1,1)` | clingo ordena funciones primero por aridad |
| las cadenas salen entre constantes y funciones | es el orden de gringo, no un error |
| la constante `a` y la cadena `"a"` se confunden | ambas se convirtieron en el mismo `str` de Python |

## Para seguir

- Referencia de `clingo.symbol`: <https://potassco.org/clingo/python-api/5.8/clingo/symbol.html>
- Experimento recomendado: mete en un programa la regla `m(X) :- X = #max { T : t(T) }.` con hechos `t(...)` de tipos mezclados (números, constantes, cadenas, funciones) y comprueba que el máximo coincide con el último elemento de `sorted` sobre esos mismos símbolos.
