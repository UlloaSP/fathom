# Decidir tú: la heurística del propagador

En el bucle de clasp hay un momento en el que el solver no puede deducir nada más y tiene que **apostar**: elegir una variable libre y darle un valor. Esa elección es la heurística de decisión, y de ella depende muchísimo el rendimiento. Una buena heurística encuentra el primer modelo en diez decisiones; una mala, en diez millones.

Los propagadores pueden tomar esa decisión por clasp mediante el método `decide`. Este ejercicio enseña a usarlo, a no colgar el solver por el camino y a reconocer cuándo basta con la heurística de dominio, que hace lo mismo sin una línea de Python.

## Dónde se decide

Recuerda el bucle de `propagator-check`. Tras cada punto fijo de propagación, si la asignación no es total, clasp decide:

```text
         propagar ──▶ punto fijo ──▶ ¿total? ── sí ──▶ check ──▶ modelo
             ▲                          │
             │                          no
             │                          ▼
             │               decide(thread_id, assignment, fallback)
             │                          │ literal elegido
             │                          ▼
             └──────────── nuevo nivel de decisión: el literal se hace verdadero
```

`decide` recibe:

| parámetro | qué es |
|---|---|
| `thread_id` | el hilo que decide |
| `assignment` | la asignación actual, igual que `control.assignment` |
| `fallback` | el literal que la heurística de clasp iba a elegir |

y devuelve el literal de solver que se hará **verdadero**. Para hacer falsa la variable 7, devuelves `-7`.

A diferencia de `propagate`, `decide` **no necesita vigilancias**. Un propagador con solo `init` y `decide` funciona: clasp lo consulta en cada decisión.

## Las tres respuestas posibles

1. **Un literal libre.** clasp abre un nivel y lo hace verdadero.
2. **`0`.** «No tengo opinión». Si hay más propagadores registrados, decide el siguiente; si ninguno decide, se usa `fallback`.
3. **`fallback` o `-fallback`.** Aceptas la variable que eligió clasp, pero puedes cambiarle el signo. Es la forma más barata de imponer una política de signo sin elegir variables.

Y una cuarta que no está permitida: devolver un literal **ya asignado**.

### Trampa: un literal asignado cuelga el solver

La documentación pide un literal libre, pero no comprueba que lo sea. Con clingo 5.8, si `decide` devuelve un literal que ya es verdadero, clasp no avanza y vuelve a llamar a `decide`. Una y otra vez:

```python
class Terco:
    def init(self, init):
        self.lits = [init.solver_literal(a.literal)
                     for a in init.symbolic_atoms.by_signature("p", 1)]

    def decide(self, thread_id, assignment, fallback):
        return self.lits[0]          # sin mirar si sigue libre
```

Con el programa `{p(1..5)}. :- not p(1).`, `p(1)` queda fijado a verdadero antes de empezar. Este propagador recibe más de trescientas mil llamadas en pocos segundos sin que la búsqueda progrese, y seguiría indefinidamente. No hay excepción ni aviso.

La regla es fácil de cumplir: **comprueba `assignment.is_free(lit)` antes de devolver nada**. Los tests de este ejercicio llevan un guardia que convierte ese cuelgue en un fallo legible, pero fuera de ellos no tendrás esa red.

## Por qué el primer modelo es un buen banco de pruebas

Con un solo hilo, la búsqueda de clasp es determinista: mismas decisiones, mismo primer modelo. Eso convierte el primer modelo en un espejo de la heurística. Con la configuración por defecto de clingo 5.8, `{p(1..5)}.` da como primer modelo el conjunto **vacío**, porque la política de signo por defecto prueba primero los átomos de las elecciones en falso.

Un `decide` que prefiere los `p(i)` en verdadero cambia eso por completo:

```python
def decide(self, thread_id, assignment, fallback):
    for lit in self.lits:
        if assignment.is_free(lit):
            return lit
    return 0
```

Primer modelo: `p(1) p(2) p(3) p(4) p(5)`. Cada decisión hace verdadero el siguiente `p` libre; cuando no queda ninguno, `0` devuelve el control a clasp.

Con varios hilos, cada uno busca por su cuenta y el primer modelo que *llega* depende de quién gane la carrera. Por eso los tests de este ejercicio usan un hilo.

## Decidir no es imponer

Una preferencia de `decide` es una apuesta, no una restricción. Si el literal preferido lleva a un conflicto, clasp aprende, retrocede y prueba otra cosa; si el valor contrario ya está forzado, el literal ni siquiera estará libre. El resultado siempre es un answer set correcto del programa. Lo que cambia es **cuál** encuentras primero y **cuánto** cuesta.

Por eso una heurística no puede romper la corrección de la búsqueda. Puede, eso sí, volverla desastrosamente lenta, o colgarla si viola la regla del literal libre.

## Lo que puedes leer de la asignación

`decide` recibe el mismo `Assignment` que `check` y `propagate`. Además de `is_free`, `is_true` y `value`, para heurísticas interesan:

| miembro | uso en una heurística |
|---|---|
| `decision_level` | profundidad actual de la búsqueda |
| `decision(n)` | qué se decidió en el nivel `n`: permite heurísticas que dependen del camino |
| `level(lit)` | en qué nivel se asignó un literal |
| `is_total` | aquí siempre `False`: si fuera total no habría nada que decidir |

## La alternativa sin Python: `#heuristic`

clasp tiene una heurística de dominio que se configura desde el propio programa. Para activarla hace falta la opción `--heuristic=Domain`; las directivas tienen esta forma:

```asp
#heuristic átomo : cuerpo. [peso, modificador]
```

Los modificadores principales:

| modificador | efecto |
|---|---|
| `level` | los átomos con mayor nivel se deciden antes que el resto |
| `sign` | peso positivo: probar primero en verdadero; negativo: en falso |
| `true` | atajo de `level` con ese peso más `sign` positivo |
| `false` | atajo de `level` con ese peso más `sign` negativo |
| `factor`, `init` | ajustan la puntuación de la heurística por defecto en lugar de sustituirla |

Para expresar «decide primero `p(3)` en verdadero, luego `p(1)` en verdadero»:

```asp
#heuristic p(3). [2,true]
#heuristic p(1). [1,true]
```

Dos trampas comprobadas con clingo 5.8:

- **Sin `--heuristic=Domain`, las directivas no hacen nada.** El programa se acepta en silencio y la búsqueda es la de siempre.
- **`level` sin signo elige la variable, pero no el valor.** Con `1{p(1..3)}1.` y `#heuristic p(2). [5,level]`, clasp decide `p(2)` primero… en falso, por la política de signo por defecto, y el primer modelo es `p(3)`. Si quieres el valor, usa `true` o `false`.

### ¿Cuándo elegir cada una?

| situación | herramienta |
|---|---|
| la preferencia es fija y se puede escribir sobre átomos | `#heuristic` |
| la preferencia depende de cálculos externos o del estado de un propagador | `decide` |
| la decisión depende del camino recorrido (qué se decidió antes) | `decide` |
| buscas rendimiento máximo | `#heuristic`, que no cruza a Python en cada decisión |

La tarea 4 te pide comprobar que las dos llegan al mismo primer modelo cuando expresan la misma preferencia.

## Errores frecuentes

| síntoma | causa |
|---|---|
| el solver se queda colgado sin consumir modelos | `decide` devuelve un literal ya asignado |
| la preferencia parece no tener efecto | el átomo no existe tras el grounding, o lo fijó la propagación antes de decidir |
| el primer modelo cambia entre ejecuciones | usas varios hilos |
| `#heuristic` no cambia nada | falta `--heuristic=Domain` |
| el átomo se decide primero pero con el valor contrario | usaste `level` sin `sign`, o el signo equivocado en el literal |
| `KeyError` o `None` al buscar un átomo en `init` | `symbolic_atoms[símbolo]` devuelve `None` si el átomo no está en el programa ground |

## Para seguir

- `Propagator.decide` en la referencia: <https://potassco.org/clingo/python-api/5.8/clingo/propagator.html>
- *Potassco User Guide*, sección sobre la heurística de dominio y `#heuristic`: <https://github.com/potassco/guide/releases>
- Gebser, Kaufmann, Otero, Romero, Schaub, Wanko, *Domain-specific Heuristics in Answer Set Programming* (AAAI 2013): el diseño de `#heuristic`.
