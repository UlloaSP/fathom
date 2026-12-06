# Pistas

## General

- Todos los métodos de `Application` son opcionales. Ve añadiéndolos tarea a tarea.
- Prueba a mano mientras trabajas: `python clingo_app.py items.lp 0 --help` te enseña tus opciones.

## 1. La aplicación base

- `for path in files: control.load(path)`.
- `control.add(...)` con el programa de elección, luego `control.ground()` y `control.solve(on_model=...)`.
- `clingo_main(app, list(args))` devuelve el código de salida.

## 2. Opciones

- `options.add("Subconjuntos", "max-size", "Tamaño máximo", self._parse_max, argument="<n>")`.
- `options.add_flag("Subconjuntos", "show-size", "Imprime el tamaño", self.show_size)`.
- En el parser: `int(value)` dentro de `try`; devuelve `False` ante `ValueError` o números negativos.
- Añade las restricciones de tamaño en `main` solo si la opción se usó.

## 3. Validación

- `return self.max_size is None or self.min_size <= self.max_size`.

## 4. Salida de modelos

- No llames a `printer()`: su salida va por el búfer de C y aparecería después de tus `print`.
- `print(" ".join(str(s) for s in model.symbols(shown=True)))`.
- Después, `if self.show_size.flag: print(f"elementos: {n}")`.

## 5. Mensajes

- `self.messages.append((code, message))`. Nada más: el logger no debe lanzar excepciones.
