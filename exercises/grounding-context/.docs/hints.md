# Pistas

## General

- Todo lo que entra en tus funciones es `Symbol`, y todo lo que sale tiene que serlo.
- Las excepciones que lances dentro de una función salen de `ground` con su tipo original.

## 1. Un contexto matemático

- `math.gcd` hace el trabajo; tú solo conviertes: `Number(math.gcd(a.number, b.number))`.
- Para varios valores, devuelve una lista: `[Number(d) for d in ...]`.
- `str.split()` sin argumentos ya parte por cualquier cantidad de espacios y devuelve `[]` para la cadena vacía.
- La cadena de un `Symbol` de tipo cadena está en `s.string`, sin comillas.

## 2. Un puente para funciones normales

- Comprueba `bool` **antes** que `int`: `isinstance(True, int)` es verdadero.
- `clingo.Tuple_([...])` construye una tupla.
- clingo busca las funciones con `getattr(contexto, nombre)`. Implementa `__getattr__` en `PyContext` y devuelve un envoltorio que convierta argumentos y resultado.
- `__getattr__` solo se invoca cuando el atributo no existe por la vía normal. Si el nombre no está registrado, lanza `AttributeError(nombre)`.
- Guarda las funciones en un atributo con un nombre que no pueda chocar con el de una función de usuario.

## 3. Funciones que nadie define

- `clingo.Control(logger=f)`, donde `f(code, message)`.
- Filtra por `code == clingo.MessageCode.OperationUndefined` y luego busca en `message` el patrón `function '...' not found`.
- Una expresión regular como `r"function '([^']+)' not found"` extrae el nombre.

## 4. Programas con `#script`

- `from clingo.script import enable_python` y llama a `enable_python()` antes de `add`.
- `ctl.ground(context=None)` equivale a no pasar contexto, así que puedes pasarlo siempre.
