# Instrucciones

Vas a construir `subconjuntos`, un ejecutable con la interfaz de clingo que enumera subconjuntos de los ítems declarados en sus ficheros de entrada:

```asp
% items.lp
item(a;b;c).
```

```text
$ python clingo_app.py items.lp 0 --max-size=1 --show-size
subconjuntos version 1.0
Reading from items.lp
Solving...
Answer: 1 (Time: 0.000s)

elementos: 0
Answer: 2 (Time: 0.000s)
selected(c)
elementos: 1
...
```

Los tests ejecutan la aplicación con `run(args)`, que devuelve `(código de salida, aplicación)`, y leen la salida con `capfd`.

## 1. La aplicación base

- `__init__` inicializa los atributos que los tests consultan: `min_size = 0`, `max_size = None`, `show_size = Flag(False)`, `models = []` y `messages = []`.
- `main(control, files)` carga cada fichero, añade el programa que elige los subconjuntos, hace el grounding y resuelve. Guarda cada modelo en `self.models` como lista ordenada de cadenas.

  ```asp
  { selected(X) : item(X) }.
  #show selected/1.
  ```

- `run(args)` crea una `SubsetApp`, llama a `clingo_main` con los argumentos y devuelve `(código, app)`.

Los tests comprueban, entre otras cosas, que la cabecera empieza por `subconjuntos version 1.0` y que los códigos de salida son 10, 20 o 30 según el caso.

## 2. Opciones

Registra en `register_options` tres opciones en el grupo que quieras:

| opción | tipo | efecto en `main` |
|---|---|---|
| `--min-size=<n>` | entero ≥ 0 | añade `:- #count { X : selected(X) } < n.` |
| `--max-size=<n>` | entero ≥ 0 | añade `:- #count { X : selected(X) } > n.` |
| `--show-size` | flag | ver tarea 4 |

Un valor que no sea un entero no negativo debe hacer que el parser devuelva `False`. clingo abortará sin llamar a `main`.

## 3. Validación

Implementa `validate_options`: si se dieron las dos opciones y `min_size > max_size`, devuelve `False`. Si no, `True`.

Recuerda que, en este caso, clingo devuelve el código 0. Los tests comprueban que no se resolvió nada y que hubo un mensaje de error.

## 4. Salida de modelos

Implementa `print_model` de forma que, tras cada `Answer: N`:

1. la primera línea sea el modelo: los átomos visibles separados por espacios (una línea vacía si no hay ninguno);
2. si se pasó `--show-size`, la siguiente línea sea `elementos: N`.

Los tests exigen ese orden exacto. Lee la trampa de los dos búferes en la introducción antes de llamar a `printer`.

## 5. Mensajes

Implementa `logger` para que guarde cada mensaje en `self.messages` como tupla `(código, texto)` en lugar de imprimirlo.

Con un fichero que contiene `item(b) :- ghost.`, el aviso de átomo indefinido debe acabar en `messages` y no en `stderr`. Con un fichero inexistente, el código de salida es 65 y el mensaje menciona el nombre del fichero.
