# Programas por partes

Hasta ahora cada `Control` ha tenido una vida corta: un `add`, un `ground`, un `solve`, y a la basura. Pero un `Control` puede vivir mucho más. Puede instanciar un trozo del programa, resolver, instanciar otro trozo y volver a resolver, conservando todo lo anterior. Ese modo de trabajo se llama **resolución multi-shot**, y su primera pieza es la directiva `#program`, que divide el texto en partes que se instancian por separado y, si hace falta, con parámetros.

Este ejercicio va de esa pieza: cómo se declaran las partes, cómo se identifican, qué pasa con los parámetros y, sobre todo, qué reglas impone clingo cuando instancias en varias rondas. Esas reglas son la base de los dos ejercicios siguientes, `externals` e `incremental-planner`.

## Por qué partir un programa

Piensa en un problema de planificación: no sabes cuántos pasos necesita el plan. Con un único `Control` de usar y tirar tendrías que probar con horizonte 1, tirar todo, probar con 2, tirar todo, probar con 3… y en cada intento repetir el grounding de los pasos anteriores, que no ha cambiado.

Con partes, describes **un** paso genérico una sola vez:

```asp
#program base.
at(0, 0).

#program step(t).
at(t, X+1) :- at(t-1, X).
```

y le pides a clingo que instancie `step(1)`, luego `step(2)`, luego `step(3)`. Cada grounding añade solo lo nuevo, y el solver conserva lo que aprendió en las rondas anteriores. Ese es el motor de todo el nivel 4.

## Anatomía de `#program`

```asp
a.                       % sin directiva previa: parte base/0

#program step(t).        % parte step/1, con parámetro t
p(t).
q(t) :- p(t-1).

#program pair(x, y).     % parte pair/2
r(x, y).

#program base.           % vuelve a base/0: se suma a lo de arriba
b.
```

Reglas que conviene tener claras:

- Todo lo que aparece antes del primer `#program` pertenece a `base`.
- Cada directiva abre una parte que llega hasta la siguiente directiva o hasta el final del texto.
- Si dos trozos usan el mismo nombre y la misma aridad, se **concatenan**. `#program a. x. #program b. y. #program a. z.` deja `x.` y `z.` en la parte `a`.
- Los parámetros son **constantes** (minúscula inicial), no variables. `#program step(T).` es un error de sintaxis: `unexpected <VARIABLE>`.
- Una parte se identifica por **nombre y aridad**. `step/1` y `step/2` son partes distintas que pueden convivir en el mismo programa.

Desde Python, la forma larga de `add` hace lo mismo que la directiva:

```python
ctl.add("step", ["t"], "p(t). q(t) :- p(t-1).")
# equivale a ctl.add("#program step(t). p(t). q(t) :- p(t-1).")
```

## Instanciar partes desde Python

`ground` recibe una lista de pares `(nombre, argumentos)`:

```python
from clingo import Number, Function

ctl.ground([
    ("base", []),
    ("step", [Number(1)]),
    ("pair", [Function("lunes"), Number(7)]),
])
```

Durante el grounding, cada aparición del parámetro se sustituye por el símbolo que le pasas. No es una sustitución de texto: es un término ya construido. Por eso puedes pasar cualquier `Symbol`, sea un número, una constante, una cadena o una función:

```python
ctl.add("#program step(t). p(t). s(f(t)).")
ctl.ground([("step", [Function("k")])])      # p(k), s(f(k))
```

### Los argumentos tienen que ser `Symbol`

```python
>>> ctl.ground([("step", [1])])
AttributeError: 'int' object has no attribute '_rep'
```

clingo no convierte enteros de Python. Necesitas `Number(1)`. El mensaje de error es críptico porque sale de la capa CFFI, que intenta leer el puntero interno (`_rep`) del objeto que le diste.

### Los errores silenciosos

Esta es la parte que más tiempo hace perder:

| lo que haces | lo que pasa |
|---|---|
| `ground([("nada", [])])` con una parte que no existe | nada; ni error ni aviso |
| `ground([("step", [])])` cuando `step` tiene un parámetro | nada; `step/0` no existe |
| pasas `Function("k")` a una parte que hace `t+1` | la regla con `k+1` desaparece con un aviso `info: operation undefined` |
| un `#const n=3.` y una parte `#program step(n).` | gana la constante: `step(7)` produce `p(3)` |

El último caso merece una prueba propia:

```python
ctl.add("#const n=3. #program step(n). p(n).")
ctl.ground([("step", [Number(7)])])
# answer set: p(3)
```

Las constantes de `#const` se sustituyen antes que los parámetros. Si un parámetro se llama igual que una constante, el parámetro no llega a usarse nunca. No hay aviso.

## Una llamada con varias partes no es lo mismo que varias llamadas

```python
ctl.ground([("base", []), ("step", [Number(1)]), ("step", [Number(2)])])
```

instancia las tres partes **en el mismo paso**. Para clingo es un único bloque de programa ground que pasa al solver de golpe.

```python
ctl.ground([("base", [])])
ctl.solve()
ctl.ground([("step", [Number(1)])])
ctl.solve()
```

son **dos pasos**. Entre uno y otro ha habido una búsqueda, y eso cambia las reglas del juego, como vas a ver.

```text
  paso 1                     paso 2                     paso 3
┌────────────┐  solve  ┌────────────────┐  solve  ┌────────────────┐
│ ground     │ ──────▶ │ ground step(1) │ ──────▶ │ ground step(2) │ ──▶ …
│ base       │         │ (solo lo nuevo)│         │ (solo lo nuevo)│
└────────────┘         └────────────────┘         └────────────────┘
     átomos de base          átomos de step(1)         átomos de step(2)
     quedan cerrados         quedan cerrados           quedan cerrados
```

## La regla de oro: un átomo se define en un solo paso

clingo exige que cada átomo reciba **todas** sus reglas en el mismo paso. Cuando un paso termina con un `solve`, los átomos que aparecieron en cabezas de regla quedan cerrados. Si un paso posterior intenta darles una regla nueva, el grounding falla:

```python
ctl.add("#program step(t). {p(t)}.")
ctl.ground([("step", [Number(1)])])
ctl.solve()
ctl.ground([("step", [Number(1)])])
# RuntimeError: redefinition of atom <'p(1)',1>
```

El `1` del mensaje es el literal interno del átomo en el solver. Tres matices importantes, todos comprobados con clingo 5.8:

1. **Si no has resuelto entre medias, no hay error.** Instanciar `step(1)` dos veces seguidas, sin `solve` en medio, simplemente funde las reglas en el mismo paso.
2. **Los hechos son la excepción.** Repetir un hecho ya conocido no da error, y añadir una regla a un átomo que ya es hecho tampoco: el átomo sigue siendo verdadero y la regla nueva no aporta nada.
3. **El error salta en `ground`, no en `solve`.** Puedes capturarlo justo donde se produce.

Por qué existe la regla: el solver ya ha razonado sobre ese átomo. Puede haber aprendido cláusulas que dicen “si `p(1)` es verdadero, entonces…” basándose en que sus únicas formas de ser verdadero eran las reglas del paso 1. Añadir otra forma invalidaría ese aprendizaje. clingo prefiere prohibirlo a tener que tirar lo aprendido.

### El caso inverso: usar antes de definir

La otra mitad de la regla es menos evidente y no da ningún error:

```python
ctl.add("base", [], "q :- p(2).")
ctl.add("step", ["t"], "p(t).")
ctl.ground([("base", []), ("step", [Number(1)])])
ctl.solve()                                 # q es falso: p(2) no existe
ctl.ground([("step", [Number(2)])])
ctl.solve()                                 # p(2) es verdadero... y q sigue falso
```

Cuando gringo instanció `q :- p(2).`, `p(2)` no tenía ninguna regla. Para el grounder, un átomo sin reglas es falso, así que simplificó la regla y la tiró. Cuando `p(2)` aparece después, ya no hay ninguna regla que conecte `p(2)` con `q`.

Si necesitas que un átomo del futuro influya en una regla del presente, tienes que avisar a clingo de que ese átomo quedará abierto. Esa es exactamente la función de `#external`, el tema del siguiente ejercicio.

## Limpieza entre pasos

Después de cada búsqueda, el solver sabe cosas que el grounder no sabía: qué átomos son falsos en **todos** los modelos y cuáles son verdaderos en todos. Si la limpieza está activa, al empezar el siguiente paso clingo traslada esa información al grounder:

- los átomos que el solver ha demostrado falsos desaparecen del dominio,
- los que ha demostrado verdaderos pasan a ser hechos.

```python
ctl.add("""
{ p(1..3) }.
:- p(2).
q :- p(2).
#program next.
r(X) :- p(X).
s :- q.
""")
ctl.ground([("base", [])])
ctl.solve()
ctl.ground([("next", [])])
```

| `enable_cleanup` | dominio tras instanciar `next` |
|---|---|
| `True` (valor por defecto) | `p(1) p(3) r(1) r(3)` |
| `False` | `p(1) p(2) p(3) q r(1) r(2) r(3) s` |

Con limpieza, `p(2)` y `q` han desaparecido porque el solver demostró que eran falsos. Por eso `r(2)` y `s` ni siquiera se instancian: el grounding del paso nuevo es más pequeño. En un bucle incremental de cientos de pasos, esa diferencia se acumula.

Tres detalles de funcionamiento:

- La limpieza automática ocurre **al empezar el siguiente paso**, no al terminar `solve`. Justo después de resolver, `p(2)` todavía está en el dominio.
- `ctl.enable_cleanup = False` la desactiva. Entonces puedes llamarla tú con `ctl.cleanup()`, que solo surte efecto entre un `solve` y el siguiente `ground`.
- Un átomo eliminado por la limpieza que se define en un paso posterior se convierte en un átomo **nuevo**, sin relación con el anterior. La documentación de `Control.cleanup` lo advierte expresamente.

## Mirar el dominio: `symbolic_atoms`

Para la tarea 4 necesitas ver qué átomos hay instanciados. `ctl.symbolic_atoms` es la tabla de átomos del grounder, y se puede recorrer:

```python
[str(atom.symbol) for atom in ctl.symbolic_atoms]
```

Cada elemento es un `SymbolicAtom` con su `symbol`. El ejercicio `symbolic-atoms` desmonta esa tabla por completo. Aquí basta con recorrerla.

## Errores frecuentes

| síntoma | causa |
|---|---|
| `AttributeError: ... '_rep'` al llamar a `ground` | pasaste un `int` o un `str` de Python en vez de un `Symbol` |
| una parte no produce nada y no hay error | nombre mal escrito o aridad distinta de la declarada |
| el parámetro se ignora | hay un `#const` con el mismo nombre |
| `RuntimeError: redefinition of atom` | instanciaste otra vez una parte con reglas para átomos de un paso ya resuelto |
| una regla antigua no reacciona a un átomo nuevo | el átomo no existía al instanciar la regla; necesitas `#external` |
| el dominio no cambia tras `cleanup()` | la llamaste antes de resolver, o después del siguiente `ground` |

## Para seguir

- Referencia de `Control.ground`, `Control.cleanup` y `Control.enable_cleanup`: <https://potassco.org/clingo/python-api/5.8/clingo/control.html>
- *Multi-shot ASP solving with clingo*, de Gebser, Kaminski, Kaufmann y Schaub (TPLP, 2019), explica la semántica formal de los pasos y la condición de modularidad que hay detrás de la regla de oro: <https://arxiv.org/abs/1705.09811>
- Experimento recomendado: repite el ejemplo de “usar antes de definir”, pero añade `#external p(2).` a la parte `base`. Compara los modelos del segundo paso.
