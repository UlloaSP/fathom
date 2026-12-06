# Hola, Control

Cuando escribes `clingo programa.lp 0` en una terminal, ocurren tres cosas en orden: clingo lee el texto, lo convierte en un programa sin variables y busca sus answer sets. La API de Python te da esas tres fases por separado, como métodos de un único objeto: `clingo.Control`. Todo lo que harás en este track, desde enumerar modelos hasta escribir un propagador, pasa por ese objeto.

Este ejercicio cubre lo imprescindible: crear un `Control`, darle un programa, hacer el grounding, resolver y sacar los resultados a Python sin que nada explote por el camino. Y aquí “explotar” es literal, como verás más abajo.

## Qué hay debajo de `import clingo`

clingo no es un programa monolítico. Son dos sistemas del grupo Potassco unidos por una biblioteca en C:

- **gringo**, el *grounder*. Recibe un programa con variables y produce uno equivalente sin ellas.
- **clasp**, el *solver*. Recibe ese programa ground y busca sus modelos estables con técnicas de SAT basadas en conflictos (CDCL).
- **libclingo**, la biblioteca en C que los une y expone la API. El módulo `clingo` de Python es una capa fina sobre ella, generada con CFFI.

Esto último importa más de lo que parece. Cuando llamas a un método de `Control`, no ejecutas Python: cruzas a código nativo que gestiona su propia memoria. Las reglas de vida de los objetos (cuándo un `Model` deja de ser válido, quién puede llamar a qué y desde dónde) vienen del lado C, y Python no siempre puede protegerte de romperlas.

## El ciclo en tres verbos

```
           add / load               ground                   solve
 texto  ───────────────▶  partes  ───────────▶  programa  ───────────▶  modelos
 ASP                     (sin       (gringo)    ground       (clasp)
                          instanciar)           en el solver
```

Un `Control` es una sesión de resolución. Guarda el programa no ground que le vas añadiendo, el programa ground que ya ha pasado al solver y el estado del propio solver. Ese estado sobrevive entre llamadas, lo que permite resolver, añadir más reglas y volver a resolver sin empezar de cero. Eso es la resolución *multi-shot*, que verás en el nivel 4. Por ahora usarás cada `Control` una sola vez.

### 1. Crear el Control

```python
import clingo

ctl = clingo.Control(["0"])
```

La lista de argumentos usa la misma sintaxis que la línea de comandos. `"0"` es el número de modelos: cero significa “todos”. Sin argumentos, clingo se detiene en el primer modelo, igual que en la terminal. Cualquier opción de `clingo --help` vale aquí: `["--models=3"]`, `["0", "--opt-mode=optN"]`, `["--parallel-mode=4"]`, etc.

El constructor acepta dos parámetros más, `logger` y `message_limit`, para capturar los avisos del sistema. Los usarás en el nivel 6; de momento basta con saber que, sin `logger`, los mensajes salen por `stderr`.

### 2. Añadir el programa

```python
ctl.add("p(1..3). q(X) :- p(X), X > 1.")
```

`add` tiene dos formas:

```python
ctl.add(program)                       # atajo para la parte "base"
ctl.add("base", [], program)           # forma completa: nombre, parámetros, texto
```

La forma completa existe porque un programa puede dividirse en **partes** con la directiva `#program`, y cada parte puede tener parámetros. Todo lo que escribes fuera de un `#program` explícito pertenece a la parte `base`. Las partes con parámetros aparecen en el nivel 4.

`add` **analiza sintácticamente** el texto, pero no lo instancia. Si hay un error de sintaxis, clingo informa del detalle por el logger y lanza un `RuntimeError` con un mensaje genérico:

```python
>>> ctl.add("a :- b,, .")
<block>:1:8-9: error: syntax error, unexpected ","     # ← por stderr
RuntimeError: parsing failed                           # ← la excepción
```

La excepción solo dice `parsing failed`. La posición y la causa llegan por el canal de mensajes. Es una asimetría que conviene recordar al depurar: si capturas la excepción y la imprimes, perderás la información útil.

Para leer ficheros existe `load`:

```python
ctl.load("instancia.lp")
ctl.load("codificacion.lp")
```

`load` equivale a pasar los ficheros en la línea de comandos. Puedes combinar `load` y `add` sobre el mismo `Control`: todo acaba en las mismas partes. Un fichero inexistente también produce `RuntimeError`.

### 3. Hacer el grounding

```python
ctl.ground()
```

Sin argumentos, `ground` instancia la parte `base`. Es exactamente lo mismo que:

```python
ctl.ground([("base", [])])
```

El grounding sustituye cada variable por todos los valores con los que la regla puede llegar a aplicarse y simplifica lo que ya se sabe. Para el programa anterior, el resultado se puede ver con `clingo --text` (si el ejecutable `clingo` no está en tu PATH, usa `python -m clingo --text`; viene con el paquete de pip):

```
p(1). p(2). p(3).
q(2). q(3).
```

No queda ninguna regla: gringo ha resuelto el programa entero, porque solo contenía hechos y reglas estratificadas sin elecciones. Esto pasa a menudo con programas deterministas, y explica por qué en ellos el tiempo se va casi todo en el grounding. En cambio, con `{a}.` gringo no puede decidir nada y entrega al solver una regla de elección para que la resuelva clasp.

Si llamas a `solve` sin haber llamado a `ground`, clingo no protesta: resuelve el programa vacío y encuentra un único modelo vacío. Es un error silencioso clásico.

### 4. Resolver

```python
def on_model(model):
    print(model)

result = ctl.solve(on_model=on_model)
print(result)          # SAT, UNSAT o UNKNOWN
```

`solve` bloquea hasta terminar la búsqueda y devuelve un `SolveResult`. Por cada modelo encontrado llama a `on_model` con un objeto `clingo.Model`. El siguiente ejercicio, `solve-result`, profundiza en el resultado. Aquí lo importante es el modelo.

## El Model solo existe dentro del callback

El objeto `Model` que recibe `on_model` es una vista sobre la memoria interna de clasp en ese instante. Cuando el callback retorna, el solver sigue buscando y esa memoria se reutiliza. El `Model` no se copia, no se congela y no avisa de que ha caducado.

Prueba esto en un script:

```python
kept = []
ctl = clingo.Control(["0"])
ctl.add("{a}.")
ctl.ground()
ctl.solve(on_model=kept.append)
print(kept[0].symbols(shown=True))
```

Con clingo 5.8 en Windows, el proceso muere con un fallo de segmentación. No hay excepción ni traza, y el `print` no llega a ejecutarse. En otras plataformas puedes obtener datos basura o, peor, el resultado correcto por casualidad.

La regla es simple: **dentro del callback, extrae lo que necesites a objetos de Python**. Los `Symbol` sí son seguros fuera, porque son valores inmutables que viven en una tabla global, no en el solver. Las cadenas, aún más:

```python
models = []
ctl.solve(on_model=lambda m: models.append([str(s) for s in m.symbols(shown=True)]))
```

## Qué devuelve `Model.symbols`

`symbols` recibe cinco indicadores booleanos, todos `False` por defecto:

| indicador | qué añade |
|---|---|
| `atoms` | todos los átomos verdaderos del modelo, con o sin `#show` |
| `terms` | los términos que muestras con `#show t : cuerpo.` |
| `shown` | lo que imprimiría clingo: átomos visibles más términos mostrados |
| `theory` | átomos de teoría (nivel 9) |
| `complement` | invierte la selección: lo que es **falso** entre los seleccionados |

Como todos empiezan en `False`, **`model.symbols()` sin argumentos devuelve una lista vacía**. Es el segundo error silencioso clásico de este ejercicio.

La diferencia entre `atoms` y `shown` depende de `#show`:

```asp
p(1..2).
q(X) :- p(X).
#show q/1.
```

| llamada | resultado |
|---|---|
| `symbols(shown=True)` | `[q(1), q(2)]` |
| `symbols(atoms=True)` | `[p(1), p(2), q(1), q(2)]` |

`#show` no cambia qué es verdadero, solo qué se muestra. Hay un detalle más: `#show 42.` añade el término `42` a la salida, pero no oculta nada por sí mismo. Si quieres que solo se vea `42`, añade `#show.` (sin argumentos), que oculta todos los átomos:

```asp
a.  #show 42.            % salida: a 42
a.  #show.  #show 42.    % salida: 42
```

## Símbolos, cadenas y orden

Cada elemento de `symbols()` es un `clingo.Symbol`. `str(symbol)` produce su forma en sintaxis ASP (`p(1)`, `"texto"`, `(1,2)`), que es la forma más cómoda de comparar resultados en tests. El nivel 2 desmonta los símbolos por dentro.

Dos fuentes de desorden que tus funciones deben neutralizar:

1. **El orden de los átomos dentro de un modelo** depende de cómo los numeró el grounder. No es alfabético.
2. **El orden de los modelos** depende de las heurísticas de clasp, de la configuración y de la versión. Con `{a; b; c}.` clingo 5.8 enumera primero el modelo vacío, luego `[b]`, `[c]`… Un cambio de versión puede alterar ese orden.

Por eso los tests de este ejercicio piden listas ordenadas en los dos niveles. Ordenar por la cadena es suficiente aquí. Los `Symbol` también se pueden ordenar directamente, pero su orden es el de clingo, no el alfabético: los números van antes que las constantes, por ejemplo. Lo verás en `symbol-anatomy`.

## Tu terminal y tu código, lado a lado

| en la terminal | en Python |
|---|---|
| `clingo prog.lp 0` | `Control(["0"])`, `load("prog.lp")`, `ground()`, `solve(...)` |
| `Answer: 1` seguido de átomos | una llamada a `on_model` con `model.symbols(shown=True)` |
| `SATISFIABLE` / `UNSATISFIABLE` | el `SolveResult` que devuelve `solve` |
| `--text` | no hay equivalente directo. Lo construirás tú en el ejercicio `observer` |
| mensajes `info:` y `error:` | el `logger` del constructor |

## Errores frecuentes

| síntoma | causa |
|---|---|
| todos los modelos salen vacíos | llamaste a `model.symbols()` sin indicadores |
| siempre un único modelo vacío | olvidaste `ctl.ground()` |
| solo sale un modelo | faltan los argumentos `["0"]` |
| el proceso muere sin traza | usaste un `Model` fuera de `on_model` |
| `RuntimeError: parsing failed` sin más detalle | el detalle salió por `stderr` o por el logger |
| tests que fallan de forma intermitente | dependes del orden de modelos o de átomos |

## Para seguir

- Referencia de `clingo.control`: <https://potassco.org/clingo/python-api/5.8/clingo/control.html>
- *Potassco User Guide*, la referencia del lenguaje de entrada, incluida la directiva `#show`: <https://github.com/potassco/guide/releases>
- Experimento recomendado: ejecuta `python -m clingo --text` sobre los programas de los tests y compara lo que queda tras el grounding con lo que escribiste.
