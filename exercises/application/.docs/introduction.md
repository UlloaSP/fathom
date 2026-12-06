# Tu propio clingo

Todo lo que has hecho en este track ha sido una biblioteca: funciones de Python que crean un `Control` y devuelven listas. Pero muchos sistemas de Potassco (clingo-dl, clingcon, telingo) se usan como **ejecutables** con la misma interfaz que `clingo`: los mismos argumentos, la misma salida, las mismas opciones del solver, más algunas propias. Todos están construidos con lo que enseña este ejercicio: la clase `clingo.Application` y la función `clingo_main`.

La idea es sencilla. clingo ya sabe leer la línea de comandos, configurar el solver, imprimir modelos, estadísticas y errores, y devolver un código de salida útil para scripts. `Application` te deja reutilizar todo eso y reemplazar solo las piezas que te interesan.

## El esqueleto mínimo

```python
import sys
from clingo.application import Application, clingo_main

class MiApp(Application):
    program_name = "miapp"
    version = "1.0"

    def main(self, control, files):
        for path in files:
            control.load(path)
        control.ground()
        control.solve()

sys.exit(clingo_main(MiApp(), sys.argv[1:]))
```

```text
$ python miapp.py problema.lp 0
miapp version 1.0
Reading from problema.lp
Solving...
Answer: 1 (Time: 0.000s)

Answer: 2 (Time: 0.000s)
a
SATISFIABLE

Models       : 2
Calls        : 1
Time         : 0.004s (Solving: 0.00s 1st Model: 0.00s Unsat: 0.00s)
CPU Time     : 0.000s
```

Fíjate en lo que **no** has escrito: el análisis de `0` como número de modelos, la cabecera, el formato de `Answer:`, el resumen y las estadísticas. Todo lo pone `clingo_main`.

## Quién hace qué

`clingo_main(app, argumentos)` toma el control del proceso durante la ejecución:

```text
clingo_main(app, args)
  │
  ├─ app.register_options(options)      tus opciones se suman a las de clingo
  ├─ analiza args                       error de opción → mensaje y código 1
  ├─ app.validate_options()             False → aborta
  ├─ crea el Control con la configuración de la línea de comandos
  ├─ app.main(control, files)           o el main por defecto de clingo
  │     └─ durante solve, por cada modelo:
  │          imprime "Answer: N"
  │          app.print_model(model, printer)
  ├─ imprime el resultado y las estadísticas
  └─ devuelve el código de salida
```

Todos los métodos son opcionales. Si no defines `main`, clingo usa el suyo, que carga los ficheros, hace el grounding y resuelve: una `Application` vacía con solo `program_name` es un clingo con otro nombre.

### Atributos de clase

| atributo | efecto | por defecto |
|---|---|---|
| `program_name` | nombre en la cabecera, en la ayuda y en los errores | `"clingo"` |
| `version` | lo que muestran la cabecera y `--version` | la versión de clingo |
| `message_limit` | máximo de mensajes que llegan al logger | `20` |

### `main(control, files)`

`control` ya está creado y configurado con todas las opciones de la línea de comandos: número de modelos, `--opt-mode`, `--parallel-mode`, etc. `files` son los argumentos que no eran opciones.

**Cargar los ficheros es responsabilidad tuya.** El `main` por defecto lo hace; el tuyo no, a menos que llames a `control.load`. Si no hay ficheros, clingo imprime igualmente `Reading from stdin` en la cabecera, aunque tu `main` no lea nada.

Una excepción en `main` no se pierde: clingo imprime la traza, un `*** ERROR` con el mensaje, el resultado `UNKNOWN` y devuelve el código 65.

## Opciones propias

`register_options(options)` recibe un `ApplicationOptions` con dos métodos.

### `options.add`: opciones con valor

```python
def register_options(self, options):
    options.add("Mi grupo", "max-size", "Tamaño máximo", self.parse_max, argument="<n>")

def parse_max(self, value: str) -> bool:
    try:
        self.max_size = int(value)
    except ValueError:
        return False
    return self.max_size >= 0
```

- El primer argumento es el **grupo**: el título de la sección en `--help`.
- El segundo es el nombre. `"max-size,m"` añade además la forma corta `-m`. `",@2"` al final la oculta salvo con `--help=2`.
- El **parser** recibe el texto y devuelve `True` si es válido. Guardar el valor es asunto tuyo: clingo no lo almacena en ninguna parte.
- `multi=True` permite repetir la opción; tu parser se llamará una vez por aparición.
- `argument` cambia el nombre del valor en la ayuda (`--max-size=<n>`).

Si el parser devuelve `False`, clingo aborta antes de llamar a `main`:

```text
*** ERROR: (miapp): In context '<miapp>': 'dos' invalid value for: 'max-size'
*** Info : (miapp): Try '--help' for usage information
```

y `clingo_main` devuelve 1.

### `options.add_flag`: interruptores

```python
from clingo.application import Flag

def __init__(self):
    self.show_size = Flag(False)

def register_options(self, options):
    options.add_flag("Mi grupo", "show-size", "Imprime el tamaño", self.show_size)
```

El valor se lee con `self.show_size.flag`. Un detalle de presentación: en la ayuda aparece como `--[no-]show-size`, porque clingo genera automáticamente la forma negativa.

El objeto `Flag` tiene que existir **antes** de `register_options` y seguir siendo el mismo: clingo escribe en él directamente. Créalo en `__init__`.

## `validate_options`: coherencia entre opciones

Los parsers ven cada opción por separado. Para reglas entre opciones (que `--min-size` no supere `--max-size`), está `validate_options`, que se llama después de analizarlas todas. Devuelve `False` para abortar.

### Trampa: un rechazo sin mensaje y con código 0

Con clingo 5.8, cuando `validate_options` devuelve `False`, la salida es esta:

```text
*** ERROR: (miapp): no message
*** Info : (miapp): Try '--help' for usage information
```

y `clingo_main` devuelve **0**, el mismo código que una ejecución de `--help`. Si tu aplicación forma parte de un script, ese 0 puede pasar por éxito. Dos defensas razonables: imprimir tú mismo un mensaje explicativo a `sys.stderr` antes de devolver `False`, y, en tests, comprobar que `main` no llegó a ejecutarse en lugar de fiarte del código.

## `print_model`: controlar la salida de cada modelo

```python
def print_model(self, model, printer):
    printer()               # lo que imprimiría clingo
```

clingo imprime la cabecera `Answer: N` y luego llama a tu `print_model`. `printer` es la función que imprime el modelo con el formato por defecto. Puedes llamarla, no llamarla o imprimir algo distinto.

### Trampa: dos búferes de salida

Este código parece correcto:

```python
def print_model(self, model, printer):
    printer()
    print(f"tamaño: {len(model.symbols(shown=True))}")
```

y produce esto con clingo 5.8:

```text
Answer: 2 (Time: 0.000s)
tamaño: 1
selected(c)
```

El tamaño sale **antes** que el modelo. `printer()` escribe en el búfer de salida de C; `print` escribe en el de Python. clingo vacía el de Python al salir de `print_model` (`sys.stdout.flush()`, dice la documentación), pero el de C se vacía más tarde. Desde Python no hay forma limpia de vaciar el búfer de C.

La solución práctica es no mezclarlos: si vas a imprimir algo propio, imprime también el modelo desde Python.

```python
def print_model(self, model, printer):
    symbols = model.symbols(shown=True)
    print(" ".join(str(s) for s in symbols))
    print(f"elementos: {len(symbols)}")
```

## `logger`: interceptar mensajes

```python
def logger(self, code, message):
    self.messages.append((code, message))
```

Sin `logger`, los avisos y errores salen por `stderr`. Con él, llegan a tu método y **no** se imprimen. Sirve para silenciar avisos esperados, reformatearlos o recogerlos en tests. Los códigos son los de `clingo.MessageCode` que viste en `messages-and-errors`: `AtomUndefined`, `RuntimeError`, etc.

La documentación pide que `logger` no lance excepciones.

## Códigos de salida

`clingo_main` devuelve un entero pensado para scripts. Los observados con clingo 5.8:

| código | situación |
|---|---|
| 10 | se encontró al menos un modelo, pero la búsqueda no se agotó (por ejemplo, con el número de modelos por defecto) |
| 20 | la búsqueda se agotó sin modelos: insatisfacible |
| 30 | se encontró al menos un modelo y la búsqueda se agotó: todos enumerados u óptimo demostrado |
| 0 | no se resolvió nada: `--help`, `--version`, o `validate_options` devolvió `False` |
| 1 | error en las opciones de la línea de comandos |
| 65 | error durante la ejecución: fichero inexistente, error de sintaxis, excepción en `main` |

10 y 20 son dos bits independientes («hay modelo» y «búsqueda agotada»), y 30 es la suma. Un script puede comprobar `code & 10` para saber si hubo modelo.

## Probar una aplicación

Dos cosas cambian respecto a las funciones de los ejercicios anteriores.

**La salida viene de C.** `capsys` de pytest intercepta `sys.stdout`, pero clingo escribe directamente en el descriptor de fichero 1 sin pasar por Python. Con `capsys` leerías una cadena vacía. Usa `capfd`, que intercepta a nivel de descriptor:

```python
def test_salida(capfd):
    code = clingo_main(MiApp(), ["problema.lp"])
    out = capfd.readouterr().out
    assert "Answer: 1" in out
```

**Pasa siempre un fichero.** Sin ficheros, el `main` por defecto intenta leer `stdin`, y un test que espera entrada se queda colgado. Con tu propio `main` no ocurre, pero es buena costumbre.

`clingo_main` se puede llamar varias veces en el mismo proceso: cada llamada crea su propio `Control`. Los tests de este ejercicio lo hacen decenas de veces.

## Errores frecuentes

| síntoma | causa |
|---|---|
| la aplicación no encuentra modelos con ningún fichero | tu `main` no llama a `control.load` |
| la opción se analiza pero su valor no llega a `main` | el parser no guarda el valor en `self` |
| el flag siempre vale `False` | creaste un `Flag` nuevo en lugar de leer el que registraste |
| `validate_options` rechaza y el script cree que todo fue bien | el código de salida es 0 |
| las líneas de `print_model` salen desordenadas | mezclas `printer()` con `print` |
| los tests leen una salida vacía | usas `capsys` en lugar de `capfd` |
| un test se queda colgado | no pasaste ficheros y se lee `stdin` |

## Para seguir

- Referencia de `clingo.application`: <https://potassco.org/clingo/python-api/5.8/clingo/application.html>
- clingo-dl y clingcon como ejemplos de aplicaciones completas: <https://github.com/potassco/clingo-dl>, <https://github.com/potassco/clingcon>
- `python clingo_app.py --help`: tu propia aplicación documenta sus opciones junto a las de clingo.
