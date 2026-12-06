# Pistas

## General

- `clingo.Control(logger=lambda code, msg: lista.append((code, msg)))` es todo lo que necesitas para capturar.
- El logger **solo anota**. Una excepción lanzada dentro de él aborta el proceso.

## 1. Capturar

- Envuelve `add` y `ground` en un único `try` y captura `RuntimeError`.
- `str(exc)` da el texto de la excepción: `"parsing failed"`, `"grounding stopped because of errors"`...

## 2. Analizar un mensaje

- Separa la primera línea del resto con `text.splitlines()`.
- Una expresión regular para la primera línea, con la posición como grupo opcional:
  `^(?P<file>.*?)(?::(?P<line>\d+):(?P<column>\d+)(?:-(?:(?P<end_line>\d+):)?(?P<end_column>\d+))?)?: (?P<level>info|warning|error|note): (?P<summary>.*)$`
- El cuantificador perezoso `.*?` en `file` hace que la ruta acabe en la **primera** posición válida seguida de `: nivel:`, así que los dos puntos de `C:\` no estorban.
- Si hay `end_column` pero no `end_line`, el rango está en una sola línea: `end_line = line`.
- Quita el `:` final del resumen solo si está.

## 3. Diagnosticar

- Para saber en qué fase falló, actualiza una variable `stage` antes de cada llamada: `"parse"` antes de `add`, `"ground"` antes de `ground` y `"ok"` al terminar.
- `code.name` da el nombre del código.
- `{"code": code.name, **parse_message(text)}` combina las dos cosas en un diccionario.

## 4. Avisos como errores

- `allowed` puede ser una lista, un conjunto o una tupla: conviértelo a `set`.
- Haz el grounding fuera de cualquier `try`: así los `RuntimeError` se propagan solos.
- Después de `ground`, filtra los mensajes cuyo código no sea `RuntimeError` ni esté en `allowed`. Si queda alguno, `raise ProgramWarnings(lista)`.

## 5. El límite de mensajes

- Es `capture` con `message_limit=limit` en el constructor y `code.name` en lugar de `code`.
