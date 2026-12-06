# El árbol de configuración

Hasta ahora has configurado clingo pasando argumentos al constructor: `Control(["0"])`, `Control(["--opt-mode=optN"])`. Funciona, pero tiene dos límites. Solo puedes hacerlo una vez, al crear el objeto, y no puedes preguntar qué valor tiene una opción ni qué significa. `Control.configuration` resuelve las dos cosas: expone **todas** las opciones de clasp y gringo como un árbol que puedes recorrer, leer y modificar en cualquier momento antes de resolver.

## Lo que hay detrás

clasp guarda sus opciones en una estructura interna de opciones y valores. La biblioteca C la expone como un árbol con tres tipos de nodo, y el módulo de Python la envuelve en una única clase, `clingo.configuration.Configuration`:

| tipo de nodo | qué contiene | cómo se accede |
|---|---|---|
| **mapa** | subopciones con nombre | atributos: `conf.solve` |
| **array** | una copia del subárbol por hilo | índices: `conf.solver[1]` |
| **hoja** | un valor | atributo del nodo padre: `conf.solve.models` |

Las hojas no son objetos: al leerlas obtienes directamente su valor como `str`, o `None` si no tienen valor. Los mapas y los arrays son objetos `Configuration`.

```text
configuration                      (mapa, la raíz)
├── configuration    "auto"        (hoja: preset de clasp)
├── stats            "0"           (hoja)
├── solve                          (mapa)
│   ├── models       "-1"
│   ├── enum_mode    "auto"
│   ├── opt_mode     "opt"
│   ├── parallel_mode "1"
│   └── ...
├── asp                            (mapa: preprocesado del programa lógico)
│   ├── trans_ext, eq, backprop, no_ufs_check, ...
├── solver                         (array: uno por hilo)
│   └── [0]                        (mapa)
│       ├── heuristic "vsids,92"
│       ├── restart_on_model, sign_def, opt_strategy, ...
└── tester                         (mapa: solo para --tester)
```

En clingo 5.8 la raíz tiene estas claves: `tester`, `solve`, `asp`, `solver`, `configuration`, `share`, `learn_explicit`, `sat_prepro`, `stats`, `parse_ext` y `parse_maxsat`.

## Cómo saber qué hay en un nodo

Cada `Configuration` tiene tres herramientas de introspección:

```python
conf = ctl.configuration
conf.keys                  # ['tester', 'solve', 'asp', ...]  o None en una hoja
conf.solver.is_array       # True
len(conf.solver)           # número de hilos
conf.solve.description("models")
# 'Compute at most %A models (0 for all)\n'
```

Varias cosas que no son obvias:

- `keys` es una **propiedad**, no un método. Lo mismo `is_array`.
- `description` se pide **al padre**, con el nombre de la hoja. No puedes pedirle la descripción a la hoja porque la hoja es una cadena.
- Las descripciones son el texto de ayuda de la línea de comandos tal cual, con sus marcadores sin sustituir: `%A` es el argumento y `%D` el valor por defecto. La de `solver.heuristic` ocupa varias líneas y enumera las alternativas. Es documentación que viaja con el propio clingo y coincide siempre con tu versión.
- `len()` solo tiene sentido en arrays. Sobre un mapa devuelve `0`.
- Los índices solo funcionan en arrays. `conf["solve"]` no es una forma alternativa de acceso: lanza un `TypeError` críptico (`'<' not supported between instances of 'str' and 'int'`).

## Todo es una cadena

Este es el punto central del ejercicio. Las opciones de clasp se definen como texto que se analiza al asignarlo, igual que en la terminal. Por eso:

```python
conf.solve.models            # '-1'      ← cadena, no entero
conf.asp.no_ufs_check        # '0'       ← cadena, no booleano
conf.solver[0].heuristic     # 'vsids,92'
```

Al **escribir**, el envoltorio de Python convierte el valor con `str()`, así que `conf.solve.models = 0` funciona y se lee de vuelta como `'0'`. Pero esa conversión es ingenua: `str(True)` es `'True'`. clasp acepta varias grafías para los booleanos (`"1"`, `"yes"`, `"true"`…) y las normaliza a `'1'`/`'0'`, pero no conviene apoyarse en eso: si conviertes tú `True` en `"1"`, el código no depende de lo tolerante que sea cada opción.

Al leer, en cambio, te toca interpretar a ti. `'-1'` en `models` significa “no fijado”: clingo calcula un modelo en problemas sin optimización y, con optimización, informa de cada mejora hasta el óptimo. Un valor como `'vsids,92'` lleva un argumento después de la coma.

Cuando el valor no es válido, el error es genérico:

```python
>>> conf.solve.models = "muchos"
RuntimeError: could not set option value
>>> conf.solve.opt_mode = "bogus"
RuntimeError: could not set option value
```

El mensaje no dice qué opción ni qué valor. Si construyes una capa encima, añade tú esa información, como pide la tarea 3.

Una clave inexistente da `AttributeError`, con mensajes distintos según leas (`no attribute: nonexistent`) o escribas (`get attribute: nonexistent`). Y algunas hojas no tienen valor: todo el subárbol `tester` devuelve `None` salvo que actives el modo de pruebas.

## Constructor frente a árbol

Los argumentos del constructor y el árbol son dos vistas de las mismas opciones:

```python
ctl = clingo.Control(["0", "--opt-mode=optN", "--parallel-mode=3"])
ctl.configuration.solve.models          # '0'
ctl.configuration.solve.opt_mode        # 'optN'
ctl.configuration.solve.parallel_mode   # '3,compete'
len(ctl.configuration.solver)           # 3
```

Fíjate en `'3,compete'`: clasp completa la forma corta con el valor por defecto del segundo componente. Lo que lees es la forma normalizada, no lo que escribiste.

El árbol se consulta **cuando empieza cada `solve`**, no al hacer el grounding. Puedes cambiar `models` después de `ground` y entre dos llamadas a `solve`, y cada llamada usará el valor vigente:

```python
ctl.add("{a; b}.")
ctl.ground()
ctl.configuration.solve.models = 0      # todos: 4 modelos
ctl.solve(...)
ctl.configuration.solve.models = 2      # ahora solo 2
ctl.solve(...)
```

### La trampa de los hilos

El array `solver` tiene un elemento por hilo, y su tamaño **se fija al crear el `Control`**:

```python
ctl = clingo.Control()
ctl.configuration.solve.parallel_mode = "3"
len(ctl.configuration.solver)           # 1  (¡no 3!)
```

clingo sí resolverá con tres hilos (las estadísticas lo confirman: `summary.concurrency` vale `3.0`), pero solo podrás configurar el primero. Si quieres ajustar cada hilo por separado, pasa `--parallel-mode=N` (o `-tN`) al constructor.

Hay una segunda trampa en el mismo sitio. `conf.solver` sin índice se comporta como `conf.solver[0]`:

```python
ctl = clingo.Control(["--parallel-mode=2"])
ctl.configuration.solver.heuristic = "berkmin"
ctl.configuration.solver[0].heuristic   # 'berkmin,0'
ctl.configuration.solver[1].heuristic   # 'vsids,0'   ← sin cambios
```

Parece que configuras “el solver”, pero solo tocas el hilo 0. Para la tarea 5 tendrás que indexar cada hilo.

## Tres opciones que cambian lo que significa un modelo

Casi todas las opciones ajustan el rendimiento: el resultado es el mismo, pero se llega antes o después. Tres de ellas cambian **qué** devuelve `solve`:

| opción | valores | efecto |
|---|---|---|
| `solve.models` | `0`, `N`, `-1` | cuántos modelos enumerar |
| `solve.opt_mode` | `opt`, `optN`, `enum`, `ignore` (con cotas: `optN,10`) | cómo tratar `#minimize` / `#maximize` |
| `solve.enum_mode` | `auto`, `bt`, `record`, `brave`, `cautious`, `domRec` | cómo enumerar y qué se considera un modelo |

`enum_mode` merece un apartado propio, porque con `brave` y `cautious` deja de enumerar answer sets.

### Consecuencias valientes y cautas

- Un átomo es consecuencia **valiente** (*brave*) si es verdadero en **algún** answer set. El conjunto de todas ellas es la unión de los modelos.
- Es consecuencia **cauta** (*cautious*) si es verdadero en **todos**. El conjunto es la intersección.

Calcularlas enumerando todos los modelos y uniéndolos o intersecándolos en Python puede ser inviable: un programa puede tener millones de modelos. clasp lo hace mejor: tras cada modelo añade una restricción que obliga a que el siguiente **amplíe** la unión (brave) o **reduzca** la intersección (cautious), así que el número de pasos está acotado por el número de átomos, no por el de answer sets.

Lo que recibe `on_model` en este modo no son answer sets, sino **aproximaciones sucesivas**, y `model.type` lo indica:

```python
ctl = clingo.Control(["0", "--enum-mode=cautious"])
ctl.add("1 { a; b } 1. c. d :- a.")
ctl.ground()
ctl.solve(on_model=lambda m: print(m.type, m.symbols(shown=True)))
# ModelType.CautiousConsequences [b, c]
# ModelType.CautiousConsequences [c]
```

El primer “modelo” es un answer set cualquiera. Cada uno de los siguientes es una intersección más pequeña. **Solo el último es la respuesta**, y solo si la búsqueda terminó (`models` debe ser `0`). Con `brave` ocurre lo mismo al revés: `[b, c]` y luego `[a, b, c, d]`.

Si el programa no tiene answer sets, no hay consecuencias de ningún tipo y `on_model` no se llama nunca: decide tú qué significa eso en tu API.

## Presets

La hoja `configuration` selecciona un preset de clasp (`auto`, `frumpy`, `jumpy`, `tweety`, `handy`, `crafty`, `trendy`, `many`, o la ruta de un fichero de configuración). Cada preset es un paquete de valores para el subárbol `solver`: heurística, reinicios, borrado de nogoods. Cambiar el preset cambia de golpe muchas hojas, y el orden importa:

```python
ctl = clingo.Control()
ctl.configuration.solver[0].heuristic = "berkmin"
ctl.configuration.configuration = "jumpy"
ctl.configuration.solver[0].heuristic      # 'vsids,0'  ← tu cambio se ha perdido
```

Al asignar el preset desde el árbol, se reescriben sus hojas, incluidas las que habías tocado. Fija primero el preset y después las hojas sueltas. En el constructor no pasa: `Control(["--configuration=jumpy", "--heuristic=berkmin"])` deja `berkmin` sea cual sea el orden de los argumentos, porque la línea de comandos aplica el preset como base y las opciones explícitas encima.

Explorar los presets con `config_tree` es una buena forma de ver qué hace cada uno.

## Errores frecuentes

| síntoma | causa |
|---|---|
| `if conf.solve.models == 0:` nunca se cumple | el valor es la cadena `'0'` |
| `conf.asp.no_ufs_check = True` se comporta raro | `str(True)` es `'True'`. Convierte a `"1"` |
| `RuntimeError: could not set option value` sin pista | valor no válido. Envuelve el error con la ruta y el valor |
| solo cambia la heurística del primer hilo | `conf.solver.x` equivale a `conf.solver[0].x` |
| `len(conf.solver)` es 1 tras fijar `parallel_mode` | el número de hilos del array se decide en el constructor |
| la última “respuesta” con `cautious` no es la intersección | `models` no estaba en `0` y la búsqueda se cortó antes |
| `TypeError` con `conf["solve"]` | los índices son solo para arrays. Usa `getattr` |

## Para seguir

- Referencia de `clingo.configuration`: <https://potassco.org/clingo/python-api/5.8/clingo/configuration.html>
- `python -m clingo --help=3` imprime todas las opciones con sus descripciones: es el mismo texto que devuelve `description`.
- Experimento: compara `config_tree(Control(["--configuration=jumpy"]))` con el árbol por defecto y anota qué hojas de `solver.0` cambian.
