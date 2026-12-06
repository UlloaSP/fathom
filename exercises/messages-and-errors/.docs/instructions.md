# Instrucciones

Vas a escribir en `messages.py` las piezas de un pequeño diagnosticador: capturar los mensajes, analizarlos, clasificarlos por fase, convertir avisos en errores y entender el límite de mensajes. La clase `ProgramWarnings` ya está escrita; la usarás en la tarea 4.

## 1. Capturar

Implementa `capture(program)`.

- Crea un `Control` con un logger que guarde cada mensaje como el par `(código, texto)`, en orden de llegada.
- Añade el programa y haz el grounding. No resuelvas.
- Devuelve `(mensajes, error)`, donde `error` es el texto del `RuntimeError` si lo hubo y `None` si no.
- `capture` **nunca lanza** `RuntimeError`.

```python
>>> capture("a :- b,, .")
([(<MessageCode.RuntimeError: 1>, '<block>:1:8-9: error: syntax error, unexpected ","\n')], 'parsing failed')
```

## 2. Analizar un mensaje

Implementa `parse_message(text)`.

Devuelve un diccionario con estas claves:

| clave | contenido |
|---|---|
| `file` | `<block>`, `<cmd>` o la ruta del fichero |
| `line`, `column` | inicio de la posición, como `int`; `None` si el mensaje no tiene posición |
| `end_line`, `end_column` | fin de la posición; si el rango está en una sola línea, `end_line` es igual a `line` |
| `level` | `"info"`, `"warning"` o `"error"` |
| `summary` | el resumen de la primera línea, sin los dos puntos finales |
| `detail` | las líneas siguientes, cada una sin espacios al principio ni al final, unidas con `"\n"` y sin líneas vacías; `""` si no hay |

```python
>>> parse_message("<block>:1:6-7: info: atom does not occur in any rule head:\n  b\n")
{'file': '<block>', 'line': 1, 'column': 6, 'end_line': 1, 'end_column': 7,
 'level': 'info', 'summary': 'atom does not occur in any rule head', 'detail': 'b'}
```

Debe funcionar con rangos de varias líneas (`<block>:1:1-2:13`), con mensajes sin posición (`<cmd>: error: ...`) y con rutas de Windows (`C:\work\enc.lp:3:8-12`).

## 3. Diagnosticar

Implementa `diagnose(program)`.

- `stage` es `"parse"` si falló `add`, `"ground"` si falló `ground` y `"ok"` si no falló nada.
- `errors` contiene los mensajes con código `RuntimeError` y `warnings` todos los demás, en orden de llegada.
- Cada elemento es el diccionario de `parse_message` con una clave más, `code`, que contiene el **nombre** del código (`"AtomUndefined"`).

```python
>>> d = diagnose("p(1).\nq(X) :- not r(X).")
>>> d["stage"], d["errors"][0]["summary"], d["errors"][0]["line"]
('ground', 'unsafe variables in', 2)
```

## 4. Avisos como errores

Implementa `strict_ground(program, allowed=())`.

- Hace el grounding de `program` y devuelve el `Control` listo para resolver.
- Si se produjo algún aviso cuyo código no esté en `allowed`, lanza `ProgramWarnings` con la lista de pares `(código, texto)` de esos avisos.
- Los errores de clingo (`RuntimeError`) se propagan sin tocarlos.
- Lee en la introducción por qué no puedes lanzar la excepción desde el logger.

## 5. El límite de mensajes

Implementa `limited(program, limit)`.

- Como `capture`, pero con `message_limit=limit` y devolviendo solo los **nombres** de los códigos.

```python
>>> limited("a :- b. c :- d. e :- f.", 2)
(['AtomUndefined', 'AtomUndefined'], None)
>>> limited("a :- b,, . c :- .. . d :- ,,.", 1)
(['RuntimeError'], 'too many messages.')
```
