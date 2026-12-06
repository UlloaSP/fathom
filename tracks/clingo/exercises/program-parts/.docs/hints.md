# Pistas

## General

- Los argumentos de `ground` tienen que ser `clingo.Symbol`. `Number(3)` para números y `Function("lunes")` para constantes.
- Una parte se identifica por nombre **y** aridad. Si algo no se instancia, revisa ambas cosas.

## 1. Instanciar partes con argumentos

- Escribe una función auxiliar que convierta un argumento de Python en `Symbol`. La usarás también en la tarea 3.
- Cuidado: `isinstance(True, int)` es `True` en Python. Los tests no pasan booleanos, pero conviene saberlo.
- `String("lunes")` produciría `"lunes"` con comillas. Aquí quieres la constante.

## 2. Paso a paso

- En el paso 0 instancias `[("base", [])]`; en el paso `t` instancias `[("step", [Number(t)])]`.
- No hace falta enumerar todos los modelos: con un `Control()` sin argumentos basta, porque como mucho hay uno.
- Para distinguir “no hay modelo” de “modelo vacío”, recoge los modelos en una lista y mira si quedó vacía.

## 3. Un Control que no se repite

- Guarda en un `set` las claves `(nombre, tupla_de_símbolos)` que ya instanciaste. Los `Symbol` son hashables.
- Convierte los argumentos a `Symbol` **antes** de construir la clave: así `1` y `"1"` dan claves distintas y la comparación es la de clingo.
- El último test de esta tarea muestra el error que evitas. Léelo.

## 4. Qué deja la limpieza

- La propiedad es `ctl.enable_cleanup`; asígnala antes de instanciar nada.
- No tienes que llamar a `ctl.cleanup()`: la limpieza automática se ejecuta sola al empezar el `ground` de `next_part`.
- Cada elemento de `ctl.symbolic_atoms` tiene un atributo `symbol`.
