# Instrucciones

Vas a escribir funciones que clingo llamará durante el grounding, y un par de utilidades para detectar y combinar fuentes de funciones.

## 1. Un contexto matemático

Implementa los tres métodos de `MathContext`. Todos reciben `Symbol` y devuelven `Symbol` o listas de `Symbol`.

- `gcd(a, b)`: el máximo común divisor de dos números.
- `divisors(n)`: todos los divisores positivos de `n`, como una lista de números. Si `n` no es positivo, lanza `ValueError`.
- `words(s)`: parte la cadena `s` por espacios en blanco (cualquier cantidad) y devuelve cada palabra como cadena de clingo. Una cadena vacía no produce ninguna palabra.

```asp
g(@gcd(12, 18)).          % g(6).
d(@divisors(6)).          % d(1). d(2). d(3). d(6).
w(@words("hola mundo")).  % w("hola"). w("mundo").
```

## 2. Un puente para funciones normales

Implementa `to_symbol(value)` y la clase `PyContext`.

`to_symbol` convierte un valor de Python en `Symbol`:

| valor | resultado |
|---|---|
| `int` | número |
| `str` | cadena de clingo (`String`) |
| `tuple` | tupla de clingo, convirtiendo cada elemento |
| `Symbol` | el mismo símbolo |
| cualquier otra cosa, incluidos los `bool` | `TypeError` |

`PyContext(**funciones)` construye un contexto a partir de funciones de Python que no saben nada de clingo:

- Al llamar a `@nombre(...)`, cada argumento se convierte a Python: los números en `int`, las cadenas en `str` y cualquier otro símbolo se pasa tal cual.
- El resultado se convierte con `to_symbol`. Si es una **lista**, cada elemento se convierte y se devuelven todos.
- Si el programa llama a una función que no se registró, debe producirse un `AttributeError`.

```python
>>> ctx = PyContext(double=lambda x: 2 * x, shout=lambda s: s.upper() + "!")
# a(@double(21)). b(@shout("hola")).   →   a(42). b("HOLA!").
```

## 3. Funciones que nadie define

Implementa `undefined_functions(program)`.

- Instancia el programa **sin** contexto, capturando los mensajes de clingo con un `logger`.
- Devuelve, ordenados y sin repetir, los nombres de las funciones `@` que clingo informa como no encontradas.
- Otros avisos de “operación indefinida”, como `a+1`, no cuentan.

```python
>>> undefined_functions("p(@foo(1)). q(@bar). r(@foo(2)).")
['bar', 'foo']
```

## 4. Programas con `#script`

Implementa `ground_with_script(program, context=None)`.

- El programa puede contener bloques `#script (python) … #end.`. Haz que funcionen.
- Si se pasa `context`, úsalo en el grounding.
- Devuelve todos los answer sets: listas ordenadas de símbolos visibles, dentro de una lista ordenada.

Los tests de esta tarea comprueban también dos comportamientos de la introducción: que el contexto gana al script y que las funciones de un script son visibles desde otros `Control`.
