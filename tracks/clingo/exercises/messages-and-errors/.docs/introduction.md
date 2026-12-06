# Mensajes y errores

En `hello-control` viste una asimetría incómoda: ante un error de sintaxis, clingo lanza `RuntimeError: parsing failed` y la explicación útil (la línea, la columna, el token inesperado) sale por otro lado, por `stderr`. No es un descuido. clingo tiene **dos canales** para comunicarse contigo, y cada uno tiene un propósito distinto:

- las **excepciones** dicen *que* algo ha fallado y detienen la operación;
- los **mensajes** dicen *qué* ha pasado y *dónde*. Pueden ser errores, pero también avisos que no detienen nada.

Este ejercicio va del segundo canal: cómo escucharlo, cómo interpretar lo que dice y cómo combinarlo con las excepciones para saber exactamente qué le pasa a un programa.

## El logger

El constructor de `Control` acepta dos parámetros que hasta ahora has ignorado:

```python
ctl = clingo.Control(logger=mi_funcion, message_limit=20)
```

`logger` es cualquier callable que reciba dos argumentos: un `clingo.MessageCode` y el texto del mensaje. Sin logger, clingo escribe el texto en `stderr`. Con logger, el texto te llega a ti y no se imprime nada.

```python
messages = []
ctl = clingo.Control(logger=lambda code, msg: messages.append((code, msg)))
ctl.add("a :- b.")
ctl.ground()
messages
# [(<MessageCode.AtomUndefined: 2>,
#   '<block>:1:6-7: info: atom does not occur in any rule head:\n  b\n')]
```

El logger se fija al crear el `Control` y no se puede cambiar después. Recibe los mensajes de `add`, `load` y `ground`, que es donde se producen casi todos.

### Nunca lances excepciones desde el logger

El logger se ejecuta **dentro** del código C de clingo, en una zona marcada como “no puede fallar”. Si tu función lanza una excepción, Python no puede devolverla a tu código: clingo imprime la traza y aborta el proceso entero.

```python
def strict(code, msg):
    raise ValueError(msg)

ctl = clingo.Control(logger=strict)
ctl.add("a :- b.")
ctl.ground()
# Traceback ... ValueError ...
# PANIC: exception in nothrow scope        ← el proceso termina con código 1
```

Ningún `try` alrededor de `ground` te salva, ni se ejecuta un `finally`. La regla: el logger **solo anota**. Si quieres convertir avisos en errores (la tarea 4), anótalos y lanza la excepción tú mismo, después de que `ground` haya retornado.

## Los códigos

`MessageCode` tiene siete valores. Seis son avisos y uno agrupa todos los errores:

| código | nivel en el texto | cuándo aparece | ejemplo que lo produce |
|---|---|---|---|
| `AtomUndefined` | `info` | un átomo del cuerpo no aparece en ninguna cabeza, o un `#show p/n` no encuentra átomos | `a :- b.` |
| `OperationUndefined` | `info` | una operación aritmética no tiene sentido; la regla se descarta para ese caso | `p(1+a).`, `X/0`, `1..n` con `n` constante simbólica |
| `FileIncluded` | `warning` | un `#include` repite un fichero ya incluido | `#include "a.lp". #include "a.lp".` |
| `GlobalVariable` | `info` | una variable global aparece en la tupla de un elemento de agregado | `:- #count{ X : q(Y) } > 0, X = 1.` |
| `VariableUnbounded` | `info` | código heredado de versiones antiguas; es raro verlo en clingo 5 | |
| `Other` | | cajón de sastre para avisos sin código propio | |
| `RuntimeError` | `error` | cualquier error: sintaxis, variables no seguras, fichero inexistente, constante redefinida... | `a :- b,, .` |

Los avisos con nivel `info` son el grounder diciéndote “he hecho algo que quizá no esperabas”. Casi siempre delatan una errata. `a :- b.` es correcto, pero si `b` no se deriva en ninguna parte, lo más probable es que quisieras escribir otro nombre. Por eso merece la pena que tu herramienta los trate como errores, al menos de forma opcional.

Puedes silenciar avisos desde los argumentos, igual que en la terminal: `Control(["--warn=none"])` los apaga todos y `Control(["-Wno-atom-undefined"])` solo ese. Los errores no se pueden silenciar.

## Tres fases, tres excepciones

Los errores pueden surgir en distintos momentos, y la excepción cambia según el momento:

```text
 add / load ──────────▶ ground ──────────────────────────▶ solve
     │                     │
     │ sintaxis, léxico,   │ variables no seguras, átomos de teoría
     │ #include roto,      │ sin definir...
     │ #const redefinida   │
     ▼                     ▼
 RuntimeError(             RuntimeError(
  "parsing failed")         "grounding stopped because of errors")
```

| fase | excepción | ejemplos |
|---|---|---|
| `add` / `load` | `RuntimeError("parsing failed")` | `a :- b,, .`, cadena sin cerrar, `#const n=1. #const n=2.`, fichero inexistente |
| `ground` | `RuntimeError("grounding stopped because of errors")` | `p(X) :- not q(X).` (variable no segura) |
| cualquiera | `RuntimeError("too many messages.")` | se superó `message_limit` (más abajo) |

Fíjate en que **las variables no seguras se detectan en `ground`, no en `add`**. `add` solo comprueba la sintaxis; el análisis de seguridad se hace al preparar el grounding. Un programa puede “añadirse” sin problemas y fallar después.

También hay un efecto de orden. Los avisos `AtomUndefined` y `OperationUndefined` se producen *durante* la instanciación. Si el programa falla antes (un error de sintaxis o una variable no segura), esos avisos nunca llegan, porque la instanciación no empieza. Arreglar un error puede hacer aparecer avisos nuevos.

### Errores que no pasan por el logger

No todo llega por el canal de mensajes:

- Una **excepción de Python** lanzada en una función de contexto (`@f(X)`, nivel 5) se propaga tal cual desde `ground`, con su tipo original (`ValueError`, `ZeroDivisionError`...) y sin ningún mensaje.
- Algunos errores llevan la explicación en la propia excepción. Por ejemplo, un bloque `#script (python)` lanza `RuntimeError` con el texto `<block>:1:1-3:6: error: python support not available` si no has llamado antes a `clingo.script.enable_python()`, y el logger no recibe nada.
- Pedir el grounding de una parte que no existe (`ctl.ground([("nonexistent", [])])`) no produce ni mensaje ni excepción: simplemente no hace nada.

## Anatomía de un mensaje

Todos los mensajes siguen el mismo formato, heredado de los compiladores de C:

```text
<block>:1:6-7: info: atom does not occur in any rule head:
  b
└──┬──┘ │ └┬┘  └┬─┘ └──────────────┬──────────────────┘
 fichero│ columnas nivel        resumen (con ":" si sigue detalle)
      línea
```

- **fichero**: `<block>` para el texto de `add`, la ruta tal como la pasaste a `load`, y `<cmd>` cuando el problema está en la propia orden (un `load` de un fichero que no existe).
- **posición**: tiene tres formas.

| forma | significado |
|---|---|
| `fichero:3:8-12` | línea 3, columnas 8 a 12 |
| `fichero:1:1-2:13` | desde la línea 1, columna 1, hasta la línea 2, columna 13 |
| `fichero` (sin números) | no hay posición, como en `<cmd>: error: ...` |

- **nivel**: `info`, `warning` o `error`. Dentro del detalle pueden aparecer líneas con nivel `note`, que señalan otra posición relacionada.
- **resumen**: termina en `:` cuando le sigue un detalle.
- **detalle**: las líneas siguientes, sangradas con dos espacios. Puede incluir notas con su propia posición:

```text
<block>:1:1-2:13: error: unsafe variables in:
  q(X):-[#inc_base];not r(X).
<block>:1:3-4: note: 'X' is unsafe
```

El detalle muestra la regla **reescrita** por gringo, no la tuya. `[#inc_base]` es un literal interno que gringo añade a las reglas de la parte `base` para la resolución incremental.

Para analizar la cabecera, la trampa está en las rutas de Windows: `C:\work\enc.lp:3:8-12: info: ...` tiene dos puntos dentro del nombre del fichero. Si separas por `:`, partirás la ruta. Una expresión regular que busque la posición numérica **justo antes** de `: nivel:` lo resuelve.

## `message_limit`

clingo deja de informar a partir de cierto número de mensajes, 20 por defecto. Avisos y errores cuentan juntos, pero no se comportan igual al alcanzar el límite:

- Los **avisos** que superan el límite se descartan en silencio. El grounding continúa con normalidad.
- Un **error** que supera el límite aborta la operación con `RuntimeError("too many messages.")`, en lugar de la excepción normal de su fase.

```python
limited("a :- b. c :- d. e :- f.", limit=2)
# (['AtomUndefined', 'AtomUndefined'], None)     ← el tercer aviso se pierde

limited("a :- b,, . c :- .. . d :- ,,.", limit=1)
# (['RuntimeError'], 'too many messages.')       ← tres errores, uno visible
```

El punto exacto del corte depende de la mezcla de avisos y errores, y con `message_limit=0` todavía recibes el primer error. No construyas lógica sobre el número exacto de mensajes recibidos cerca del límite. Si necesitas todos, sube el límite.

## Errores frecuentes

| síntoma | causa |
|---|---|
| el proceso muere con `PANIC: exception in nothrow scope` | tu logger lanzó una excepción |
| `RuntimeError: parsing failed` sin más información | no capturas los mensajes, o los imprimes en otro sitio |
| el programa se añade bien pero falla al hacer el grounding | variables no seguras: se comprueban en `ground` |
| tras arreglar un error aparecen avisos nuevos | antes no llegaba a ejecutarse la instanciación |
| `too many messages.` en vez del error esperado | se superó `message_limit` |
| tu análisis de mensajes se rompe en Windows | separaste la cabecera por `:` y partiste `C:\...` |
| una excepción de tu función `@f` no aparece en el logger | las excepciones de Python se propagan directamente |

## Para seguir

- Referencia de `clingo.core` (`MessageCode`, `Logger`): <https://potassco.org/clingo/python-api/5.8/clingo/core.html>
- Referencia del constructor de `Control`: <https://potassco.org/clingo/python-api/5.8/clingo/control.html>
- Experimento: añade a tus programas reales un paso de `strict_ground` que permita solo los avisos que hayas decidido aceptar. Muchas erratas en nombres de predicados aparecen en cuanto lo activas.
