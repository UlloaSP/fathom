# Python dentro del grounding

ASP es muy bueno buscando combinaciones y bastante malo calculando. No tiene máximo común divisor, ni partición de cadenas, ni manera cómoda de consultar un diccionario o una base de datos. clingo resuelve esto con una puerta trasera: un término que empieza por `@` es una llamada a una función externa, y la API de Python te deja ser quien la responde.

```asp
g(A, B, @gcd(A, B)) :- pair(A, B).
```

Este ejercicio cubre cómo se resuelven esas llamadas, qué recibe y qué debe devolver tu función, qué ocurre cuando algo falla y cómo encaja `#script (python)`, la otra manera de definir funciones.

## Cuándo se ejecuta tu función

Lo más importante de todo: las funciones `@` se ejecutan **durante el grounding**, no durante la búsqueda.

```text
        ground                                        solve
  ┌─────────────────────────────────────┐      ┌──────────────────┐
  │ gringo instancia g(A,B,@gcd(A,B))   │      │ clasp no sabe que │
  │   con pair(12,18):                  │      │ existió @gcd:     │
  │   llama a tu gcd(12, 18) → 6        │ ───▶ │ solo ve el átomo  │
  │   produce g(12,18,6)                │      │ g(12,18,6)        │
  └─────────────────────────────────────┘      └──────────────────┘
```

Consecuencias directas:

- Tu función no sabe nada de modelos. Si escribes `b(@f(X)) :- a(X).` y `a/1` viene de una regla de elección, gringo no sabe qué `a(X)` serán verdaderos, así que llama a `f` con **todos** los valores posibles de `X`.
- Se la llama una vez por cada instanciación que la necesita, sin caché. Con `p(@f(1)). q(@f(1)).` se llama dos veces a `f(1)`. Si es cara, la memoización es cosa tuya.
- Los resultados se quedan fijos en el programa ground. Si la función depende de un estado que cambia después, los átomos ya instanciados no se enteran.

## Objetos de contexto

La forma recomendada de proporcionar funciones es pasar un objeto a `ground`:

```python
class MathContext:
    def gcd(self, a, b):
        return Number(math.gcd(a.number, b.number))

ctl.ground(context=MathContext())
```

Por dentro, cuando gringo encuentra `@gcd(12, 18)`, la capa de Python ejecuta literalmente:

```python
fun = getattr(context, "gcd")
ret = fun(Symbol(12), Symbol(18))
```

Es `getattr`, sin más. Así que sirve **cualquier** objeto con atributos invocables: una instancia de una clase, un módulo o un `types.SimpleNamespace(gcd=...)`. Y también sirve un objeto con `__getattr__`, que es lo que necesitarás en la tarea 2.

### Lo que recibe tu función

Cada argumento llega como un `clingo.Symbol`, **siempre**, aunque sea un número:

| en el programa | tu función recibe | para sacar el valor |
|---|---|---|
| `@f(3)` | `Number(3)` | `x.number` |
| `@f("hola")` | `String("hola")` | `x.string` |
| `@f(lunes)` | `Function("lunes")` | `x.name` |
| `@f(g(1))` | `Function("g", [Number(1)])` | `x.name`, `x.arguments` |
| `@f((1,2))` | una tupla: `Function("", [...])` | `x.arguments` |
| `@f(#inf)` | `Infimum` | `x.type` |

Las llamadas sin argumentos se pueden escribir con paréntesis o sin ellos: `@now()` y `@now` son equivalentes.

### Lo que puede devolver

La capa de Python trata el resultado así:

```python
symbols = list(ret) if isinstance(ret, Iterable) else [ret]
```

| devuelves | efecto |
|---|---|
| un `Symbol` | un valor |
| una lista, tupla o generador de `Symbol` | **varios** valores: la regla se instancia una vez por cada uno |
| una lista vacía | ningún valor: esa instancia de la regla desaparece |
| un `int` de Python | `AttributeError: 'int' object has no attribute '_rep'` |
| `None` | `AttributeError: 'NoneType' object has no attribute '_rep'` |
| un `str` de Python | `AttributeError: 'str' object ...`, porque una cadena es iterable y se trocea en caracteres |
| una lista de listas | `AttributeError: 'list' object ...` |

Devolver varios valores convierte la función en un generador de dominio, algo muy útil:

```asp
d(@divisors(12)).                      % d(1). d(2). d(3). d(4). d(6). d(12).
perfect(N) :- N = 2..30, N = #sum { D : D = @divisors(N), D < N }.
```

### Cuando tu función falla

Una excepción dentro de la función **atraviesa** `ground` y sale con su tipo original:

```python
>>> ctl.ground(context=MathContext())    # con d(@divisors(0)).
ValueError: divisors necesita un entero positivo, no 0
```

Esto contrasta con los errores de clingo, que llegan como `RuntimeError` genéricos. Aquí conservas el tipo y el mensaje, así que puedes capturarlos con precisión.

## Tres maneras de quedarse sin función

| situación | qué pasa |
|---|---|
| pasas un contexto y no tiene el atributo | `AttributeError` de Python; el grounding se aborta |
| no pasas contexto | mensaje `info: operation undefined: function 'f' not found`; la regla se descarta en silencio |
| pasas un contexto que evalúa a falso | se ignora por completo, como si no lo hubieras pasado |

La segunda fila tiene una trampa adicional. La documentación de `Control.ground` dice que, si omites el contexto, “se usan las funciones del módulo principal”. **En clingo 5.8 eso no ocurre.** Una función `dbl` definida a nivel de módulo en el script que ejecutas no se encuentra: obtienes el mensaje `function 'dbl' not found` y la regla desaparece. El código de `clingo/control.py` lo explica: sin contexto, ni siquiera se registra el callback de Python.

La tercera fila sale de ese mismo código, que comprueba `if context`. Si tu objeto de contexto define `__len__` y devuelve 0, o define `__bool__` y devuelve `False`, clingo lo trata como ausente. Ningún contexto razonable debería hacer eso, pero si heredas de un contenedor puede pasarte.

Como el caso sin contexto solo produce un mensaje informativo, un programa con una errata en el nombre de una función simplemente pierde reglas. Para detectarlo, captura los mensajes con un `logger` y filtra por `MessageCode.OperationUndefined`. Eso pide la tarea 3. Ten en cuenta que ese código también se usa para otras operaciones indefinidas, como `a+1` con una constante: el texto del mensaje es lo que las distingue.

## `#script (python)`

La otra manera de definir funciones es escribirlas dentro del propio programa:

```asp
#script (python)
from clingo import Number
def tri(n):
    return Number(n.number * (n.number + 1) // 2)
#end.

t(@tri(4)).
```

Es lo que se usa con el ejecutable `clingo`, donde no hay ningún código Python tuyo que pueda pasar un contexto.

### Desde el módulo de Python hay que activarlo

```python
>>> ctl.add(programa_con_script)
RuntimeError: <block>:2:1-6:6: error: python support not available
```

El módulo de Python trae el soporte de scripts **desactivado**. Hay que activarlo una vez por proceso:

```python
from clingo.script import enable_python
enable_python()
```

### Contexto y script no se combinan

Si pasas un contexto, **todas** las llamadas `@` se resuelven con `getattr` sobre él. Las funciones del script no se consultan como alternativa:

| función en el contexto | función en el script | resultado |
|---|---|---|
| sí | sí | gana el contexto |
| sí | no | el contexto |
| no | sí | `AttributeError`, porque el contexto no la tiene |
| no hay contexto | sí | el script |

### Los scripts son globales

Las funciones definidas en un `#script` se registran en un intérprete compartido por todo el proceso. Después de que un `Control` cargue un script que define `tri`, **cualquier otro** `Control` del mismo proceso puede llamar a `@tri`, aunque no tenga ningún `#script`. Es cómodo en el ejecutable `clingo`, que solo tiene un programa, pero en una aplicación con varios `Control` los nombres pueden chocar. Es otra razón para preferir los contextos, que son locales a cada llamada a `ground`.

## Contexto frente a script

| | contexto | `#script (python)` |
|---|---|---|
| dónde vive el código | en tu aplicación | dentro del programa ASP |
| alcance | una llamada a `ground` | todo el proceso |
| necesita `enable_python()` | no | sí, en el módulo de Python |
| acceso al estado de tu aplicación | directo (es tu objeto) | solo variables globales del script |
| funciona con el ejecutable `clingo` | no | sí |

## Errores frecuentes

| síntoma | causa |
|---|---|
| `AttributeError: ... '_rep'` durante `ground` | devolviste un valor de Python (`int`, `str`, `None`, lista anidada) en vez de `Symbol` |
| la regla con `@f` desaparece sin error | no pasaste contexto, o el contexto evalúa a falso |
| `AttributeError: 'X' object has no attribute 'f'` | el contexto no tiene esa función; los scripts no se consultan como alternativa |
| `python support not available` | falta `clingo.script.enable_python()` |
| `x + 1` lanza `TypeError` dentro de tu función | `x` es un `Symbol`; usa `x.number` |
| una función de otro programa aparece en el tuyo | se definió en un `#script` de otro `Control` del mismo proceso |

## Para seguir

- Referencia de `Control.ground`: <https://potassco.org/clingo/python-api/5.8/clingo/control.html>
- Referencia de `clingo.script`: <https://potassco.org/clingo/python-api/5.8/clingo/script.html>
- *Potassco User Guide*, sección sobre funciones externas y la directiva `#script`: <https://github.com/potassco/guide/releases>
- Experimento recomendado: añade un `print` dentro de una función de contexto y cuenta cuántas veces se llama con `b(@f(X)) :- a(X).` cuando `a/1` viene de una regla de elección con diez valores.
