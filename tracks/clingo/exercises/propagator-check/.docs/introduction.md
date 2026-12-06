# El primer propagador: check

Hasta ahora, todo el razonamiento lo hacía clingo: tú escribías reglas, gringo las instanciaba y clasp buscaba. Un **propagador** cambia ese reparto. Es un objeto de Python que clasp invoca *durante* la búsqueda para que le digas qué asignaciones son inaceptables y, si quieres, qué se deduce de lo que ya está asignado.

Los propagadores existen para dos situaciones. La primera, restricciones cuyo grounding explota: «como mucho K de estos diez mil átomos» se puede escribir con un agregado, pero hay restricciones (ciclos en grafos, aritmética sobre dominios grandes, comprobaciones contra un sistema externo) cuyo programa ground ocuparía gigas. La segunda, conocimiento que no está en el programa: una base de datos, un simulador, una biblioteca de geometría. En ambos casos, el propagador mira la asignación parcial del solver y responde con cláusulas.

Este ejercicio se queda en la forma más sencilla: un propagador que solo implementa `check`, es decir, que **revisa** asignaciones y rechaza las malas. El siguiente, `propagator-propagate`, enseña a deducir.

## Cómo busca clasp

Para escribir un propagador hay que saber dónde se va a ejecutar. clasp es un solver CDCL (*conflict-driven clause learning*), el mismo esquema que los solvers SAT modernos, adaptado a programas lógicos.

El solver trabaja sobre **variables booleanas**. Cada átomo del programa ground (y cada cuerpo de regla, y algunas variables auxiliares) se convierte en una variable. Una **asignación** dice, para cada variable, si es verdadera, falsa o todavía no está decidida. Un **literal** es una variable con signo: el entero positivo `5` dice «la variable 5 es verdadera»; `-5`, «es falsa».

La búsqueda alterna cuatro movimientos:

1. **Propagar.** A partir de lo asignado, deducir todo lo que se sigue. Si una cláusula `a ∨ ¬b ∨ c` tiene `a` falso y `b` verdadero, `c` tiene que ser verdadero. clasp añade además el razonamiento propio de ASP (conjuntos infundados), que impide que un átomo sea verdadero sin una regla que lo sostenga.
2. **Decidir.** Cuando la propagación no da más de sí (un *punto fijo*) y quedan variables libres, elegir una y darle un valor. Cada decisión abre un **nivel de decisión** nuevo.
3. **Resolver un conflicto.** Si una cláusula queda con todos sus literales falsos, la asignación es imposible. clasp analiza qué decisiones causaron el conflicto, **aprende** una cláusula nueva que lo resume y **retrocede** (*backjump*) hasta el nivel donde esa cláusula vuelve a ser útil.
4. **Aceptar un modelo.** Si no queda nada libre y no hay conflicto, la asignación es un answer set.

Los callbacks de un propagador se enganchan en puntos concretos de ese bucle:

```text
                  ┌────────────────────────────────────────────────────┐
                  ▼                                                    │
          ┌───────────────┐   conflicto   ┌──────────────────────┐     │
  ┌──────▶│   propagar    │──────────────▶│ analizar y aprender  │     │
  │       │ (+ propagate) │               │ backjump  (+ undo)   │─────┘
  │       └───────┬───────┘               └──────────────────────┘
  │               │ punto fijo
  │               ▼
  │   ┌────────────────────────┐   sí   ┌──────────────────┐  sin cláusulas
  │   │  ¿asignación total?    │───────▶│  check (Total)   │──────────────▶ MODELO
  │   └───────────┬────────────┘        └──────────────────┘
  │               │ no
  │               ▼
  │       check (Fixpoint)
  │               │
  │               ▼
  │       decidir (+ decide)
  │               │ nivel de decisión + 1
  └───────────────┘
```

Si `check` añade una cláusula que la asignación actual viola, el «MODELO» no llega a producirse: hay un conflicto y el bucle vuelve a la casilla de análisis. Esa es toda la mecánica de este ejercicio.

## Registrar un propagador

Un propagador es cualquier objeto con algunos de estos métodos: `init`, `propagate`, `undo`, `check` y `decide`. No hace falta heredar de nada: clingo comprueba qué métodos existen y solo llama a esos. (Existe la clase `clingo.Propagator` como referencia de la interfaz, pero heredar de ella no aporta comportamiento.)

```python
class MiPropagador:
    def init(self, init):
        ...

    def check(self, control):
        ...

ctl = clingo.Control(["0"])
ctl.register_propagator(MiPropagador())
ctl.add(programa)
ctl.ground()
ctl.solve(on_model=...)
```

Regístralo antes de llamar a `solve`. Puedes registrar varios; clasp los llama en orden de registro.

## Tres nombres para un mismo átomo

Esta es la parte que más confunde al principio, y la que más errores sutiles provoca. Un mismo átomo tiene tres identidades:

| identidad | quién la asigna | dónde la ves |
|---|---|---|
| **símbolo** | tú, en el texto | `atom.symbol`, por ejemplo `p(1)` |
| **literal de programa** | gringo, al hacer grounding | `atom.literal` en `symbolic_atoms` |
| **literal de solver** | clasp, tras preprocesar | `init.solver_literal(atom.literal)` |

Los literales de programa numeran los átomos del programa ground tal como lo produjo gringo. Pero clasp no resuelve ese programa tal cual: antes lo **preprocesa**. Detecta átomos equivalentes, fija los hechos y simplifica. El resultado es que varios átomos distintos pueden acabar en **el mismo literal de solver**.

Este experimento lo muestra con clingo 5.8:

```python
class Mapa:
    def init(self, init):
        for atom in init.symbolic_atoms:
            print(atom.symbol, atom.literal, init.solver_literal(atom.literal))

ctl = clingo.Control()
ctl.register_propagator(Mapa())
ctl.add("{a}. b :- a. c :- b. d. {e}. f :- e. f :- a.")
ctl.ground()
ctl.solve()
```

```text
símbolo   literal de programa   literal de solver
a         2                     2
b         5                     2
c         6                     2
e         4                     3
f         3                     4
d         1                     1
```

`a`, `b` y `c` comparten el literal 2: clasp ha visto que, en este programa, son verdaderos o falsos a la vez. `d` es un hecho y queda en el literal 1, que es **siempre verdadero**. Todos los hechos acaban ahí.

De esto salen dos reglas de trabajo:

- **El mapa de literal a átomo no es inyectivo.** Si tu restricción cuenta átomos, guarda cuántos átomos hay detrás de cada literal. Un propagador «como mucho uno» que cuente literales aceptaría `{p(1), p(2)}` en el programa `{p(1)}. p(2) :- p(1).`, porque los dos átomos son un único literal verdadero.
- **`solver_literal` solo está disponible en `init`.** Es un método de `PropagateInit`. Construye ahí todos los diccionarios que necesites; durante la búsqueda solo verás literales de solver.

## `init`: preparar el terreno

`init` se llama una vez antes de **cada** llamada a `solve`. En resolución multi-shot eso significa varias veces, y cada vez el programa puede haber crecido, así que reconstruye tus estructuras desde cero en lugar de acumular.

El objeto `PropagateInit` ofrece:

| miembro | para qué |
|---|---|
| `symbolic_atoms` | recorrer los átomos, igual que `ctl.symbolic_atoms` |
| `theory_atoms` | leer átomos de teoría (último momento en que están disponibles) |
| `solver_literal(lit)` | traducir un literal de programa a literal de solver |
| `add_watch(lit)` | pedir que te avisen cuando `lit` se haga verdadero (siguiente ejercicio) |
| `add_clause(clausula)` | añadir una cláusula estática, antes de empezar la búsqueda |
| `freeze_literal(lit)` | proteger un literal de la simplificación |
| `check_mode` | cuándo llamar a `check` |
| `undo_mode` | cuándo llamar a `undo` |
| `number_of_threads` | cuántos hilos de búsqueda habrá |
| `assignment` | la asignación de nivel superior: lo que ya se sabe antes de buscar |

`freeze_literal` merece una nota. La documentación de clingo pide congelar todo literal sobre el que vayas a escribir cláusulas sin vigilarlo, porque el preprocesador podría eliminar variables que nadie más usa. Los literales vigilados con `add_watch` se congelan solos. Un propagador que solo implementa `check` no vigila nada, así que debería congelar sus literales. En mis pruebas con clingo 5.8 no logré provocar la eliminación con programas pequeños, pero el contrato de la API es claro y el coste es nulo: congélalos.

## `check`: revisar y rechazar

`check(control)` recibe un `PropagateControl`. Lo que más usarás:

| miembro | qué hace |
|---|---|
| `control.assignment` | la asignación actual (un objeto `Assignment`) |
| `control.add_clause(clausula)` | añade una cláusula; devuelve `False` si hay que parar |
| `control.add_nogood(nogood)` | lo mismo, escrito como conjunto prohibido |
| `control.thread_id` | qué hilo está llamando |

Y del `Assignment`:

| método | devuelve |
|---|---|
| `is_true(lit)` / `is_false(lit)` | si `lit` está asignado a verdadero o falso |
| `is_free(lit)` | si `lit` aún no tiene valor |
| `value(lit)` | `True`, `False` o `None` |
| `is_fixed(lit)` | si el valor es definitivo (asignado en el nivel superior) |
| `is_total` | si ya no queda ninguna variable libre |
| `decision_level` | el nivel de decisión actual |
| `has_conflict` | si la asignación ya es contradictoria |

Para **rechazar** una asignación, añade una cláusula que la asignación actual haga falsa. Si en el modelo candidato son verdaderos los literales `3`, `7` y `9`, y esa combinación está prohibida:

```python
control.add_clause([-3, -7, -9])   # «no pueden ser los tres verdaderos»
# equivalente:
control.add_nogood([3, 7, 9])      # «este conjunto está prohibido»
```

La cláusula queda violada, clasp entra en análisis de conflicto, aprende y retrocede. Además, la cláusula **se queda** en la base de datos como cláusula aprendida, así que la misma combinación no volverá a aparecer en ninguna rama. (Las cláusulas aprendidas pueden borrarse más tarde si la base de datos crece. El parámetro `lock=True` de `add_clause` las protege.)

### Cláusulas pequeñas podan más

La cláusula que añades es tu **explicación** del conflicto, y su tamaño importa. Supón la restricción «como mucho 2 átomos `p`» y un candidato con `p(1)`, `p(2)`, `p(3)` y `p(4)` verdaderos. Dos explicaciones válidas:

```text
¬p(1) ∨ ¬p(2) ∨ ¬p(3) ∨ ¬p(4)     prohíbe esa combinación de cuatro
¬p(1) ∨ ¬p(2) ∨ ¬p(3)             prohíbe cualquier candidato con esos tres
```

La segunda es más corta y más general: elimina también todos los candidatos con `p(1)`, `p(2)` y `p(3)` y cualquier valor de `p(4)`. En general, explica el conflicto con el **mínimo** conjunto de literales que lo causan: K+1 literales verdaderos bastan.

### Cuando `add_clause` devuelve `False`

`add_clause` devuelve `False` cuando la cláusula provoca un conflicto que el solver tiene que procesar. A partir de ese momento la asignación que estás leyendo ya no es fiable, y la documentación lo dice sin rodeos: **retorna inmediatamente**.

Lo comprobé violando la regla, añadiendo una segunda cláusula tras recibir `False`. En una ejecución, clingo 5.8 devolvió `False` otra vez en silencio; en otra, lanzó esto:

```text
RuntimeError: Invalid addClause() on conflicting assignment
```

Es decir, el comportamiento no está definido. El patrón correcto:

```python
if not control.add_clause(clausula):
    return
```

### Las excepciones atraviesan `solve`

Si tu `check` lanza una excepción, clingo interrumpe la búsqueda y la vuelve a lanzar desde `ctl.solve(...)` con su traza original. Es cómodo para depurar: un `assert` dentro de un propagador funciona como esperas. (Con `undo` no pasa lo mismo, como verás en el siguiente ejercicio.)

## Cuándo se llama a `check`

`init.check_mode` admite cuatro valores de `clingo.PropagatorCheckMode`:

| modo | `check` se llama… |
|---|---|
| `Total` (por defecto) | solo cuando la asignación es total, justo antes de aceptar un modelo |
| `Fixpoint` | en cada punto fijo de propagación, con asignaciones parciales |
| `Both` | en ambos casos |
| `Off` | nunca |

Con `Total`, `check` actúa como un guardián en la puerta: no interviene hasta que clasp cree tener un modelo. Es lo más simple de razonar, pero el solver puede explorar mucho trabajo inútil antes de que lo rechaces.

Con `Fixpoint`, ves asignaciones parciales y puedes rechazar antes. En una asignación parcial, `is_true(lit)` es `False` para un literal libre, así que una restricción del tipo «como mucho K verdaderos» se puede comprobar sin cambiar el código: si ya hay K+1 verdaderos, da igual lo que pase con el resto.

Cuidado con la asimetría: en `Fixpoint` **no** se te garantiza una llamada con la asignación total. Si tu restricción solo se puede evaluar cuando todo está asignado (por ejemplo «exactamente K»), usa `Total` o `Both`.

Una medición con `{p(1..4)}.` y la restricción «como mucho 1», enumerando todos los modelos, en un hilo:

```text
modo        llamadas a check
Total       11
Fixpoint    22
Both        27
```

Más llamadas no significa más lento: con restricciones que podan pronto, `Fixpoint` evita ramas enteras. Pero cada llamada cruza de C a Python, y eso cuesta. Mide antes de elegir.

## Hilos

Con `--parallel-mode=N`, clasp busca con N hilos a la vez, cada uno con su propia asignación. `check` se llama desde todos ellos, y `control.thread_id` dice cuál es. Un `check` que solo lee la asignación y añade cláusulas no necesita estado por hilo. Si guardas algo que dependa de la asignación, guárdalo en una lista indexada por `thread_id` y dimensiónala en `init` con `init.number_of_threads`.

## ¿Propagador o restricción?

La restricción de este ejercicio se escribe en una línea de ASP:

```asp
:- #count { X : p(X) } > K.
```

Y es más rápida que cualquier propagador en Python: clasp la maneja con estructuras nativas y propaga en cuanto hace falta. Usamos un propagador aquí porque la restricción es fácil de verificar y deja ver la mecánica sin ruido. En la práctica, recurre a un propagador cuando la restricción no se puede expresar en ASP, cuando su grounding es inmanejable o cuando depende de algo externo al programa.

## Errores frecuentes

| síntoma | causa |
|---|---|
| la restricción deja pasar modelos con átomos equivalentes | cuentas literales de solver en lugar de átomos |
| `AttributeError` al llamar a `solver_literal` en `check` | solo existe en `PropagateInit` |
| `RuntimeError: Invalid addClause() on conflicting assignment` | seguiste añadiendo cláusulas después de un `False` |
| la búsqueda es lentísima aunque los modelos son correctos | cláusulas demasiado largas, o `check` en modo `Total` cuando podría podar antes |
| con `Fixpoint`, se cuelan modelos que violan una restricción de igualdad | `Fixpoint` no garantiza la llamada final con asignación total |
| tras el segundo `solve`, el propagador tiene datos duplicados | `init` acumuló en vez de reconstruir |

## Para seguir

- Referencia de `clingo.propagator`: <https://potassco.org/clingo/python-api/5.8/clingo/propagator.html>
- `Control.register_propagator`: <https://potassco.org/clingo/python-api/5.8/clingo/control.html>
- Gebser, Kaminski, Kaufmann, Ostrowski, Schaub, Wanko, *Theory Solving Made Easy with Clingo 5* (ICLP 2016): el artículo que introdujo esta interfaz, con su semántica precisa.
- Ejemplos oficiales de propagadores: <https://github.com/potassco/clingo/tree/master/examples/clingo>
