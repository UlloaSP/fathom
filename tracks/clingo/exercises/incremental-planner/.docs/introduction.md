# Planificador incremental

Este es un ejercicio de práctica. No introduce funciones nuevas de la API: junta las de `program-parts` y `externals` en el patrón más conocido de la resolución multi-shot, el **bucle incremental**. Es la técnica con la que clingo resuelve problemas de planificación cuando no se sabe de antemano cuántos pasos necesita el plan.

## El problema del horizonte

Un robot está en una cuadrícula y tiene que llegar a una casilla. En ASP, un plan se describe con átomos indexados por tiempo: `move(right,1)`, `move(up,2)`… y la codificación necesita saber hasta qué instante llega el tiempo. Ese límite es el **horizonte**.

Si eliges un horizonte demasiado corto, el programa es insatisfacible. Si eliges uno demasiado largo, el grounding crece sin necesidad y el plan puede tener rodeos. Lo que quieres es el **horizonte mínimo**, y para encontrarlo hay que probar: 0, 1, 2, … hasta que haya solución.

### La forma ingenua

```python
for n in range(max_horizon + 1):
    ctl = clingo.Control()
    ctl.add(encoding)
    ctl.ground([("base", [])] + [("step", [Number(t)]) for t in range(1, n + 1)] + ...)
    if ctl.solve().satisfiable:
        break
```

Funciona, pero tira todo en cada vuelta. Con horizonte final `n` instancias el paso 1 `n` veces, el paso 2 `n − 1` veces, etc.: unas `n²/2` instanciaciones de paso en lugar de `n`. Y no es solo grounding. Cada `Control` nuevo empieza con un solver vacío que no sabe nada de lo que aprendieron los anteriores: ni las cláusulas aprendidas en los conflictos ni las puntuaciones de su heurística.

### La forma incremental

Un único `Control`. En la vuelta `t` se instancia **solo** el paso `t` y se resuelve. Lo instanciado y lo aprendido en las vueltas anteriores se conserva.

Para medir la diferencia se probó una cuadrícula de 12×12 con pasillos en zigzag cuyo plan mínimo tiene 66 pasos. En la máquina donde se escribió este ejercicio, el bucle incremental tardó unas centésimas de segundo y el ingenuo casi seis segundos. La proporción exacta dependerá de tu máquina, pero el orden de magnitud no.

## Las tres partes

El patrón divide la codificación en tres partes con papeles muy distintos:

```asp
#program base.          % lo que no depende del tiempo: instancia, estado inicial
#program step(t).       % lo que pasa en el instante t: acciones y efectos
#program check(t).      % la condición de parada en el instante t
#external query(t).
:- query(t), goal(X,Y), not at(X,Y,t).
```

### Por qué la meta no va en `step`

Todo lo que instancias es **permanente**. Si `step(t)` dijera “en `t` el robot está en la meta”, esa restricción seguiría vigente en `t+1`, `t+2`… y exigiría que el robot estuviera en la meta en todos los instantes a partir de ahí. Lo que quieres decir es “en el **último** instante, el robot está en la meta”, y qué instante es el último cambia en cada vuelta.

Por eso la meta va en `check(t)`, protegida por un externo `query(t)`:

- mientras `query(t)` es verdadero, la restricción exige la meta en `t`;
- cuando `t` deja de ser el último instante, haces falso `query(t)` y la restricción deja de actuar.

### Por qué `release` y no `assign False`

Las dos opciones desactivan la restricción, pero no son equivalentes:

| | `assign_external(query(t), False)` | `release_external(query(t))` |
|---|---|---|
| efecto en la búsqueda | la restricción no actúa | la restricción no actúa |
| ¿se puede revertir? | sí | no |
| qué queda en el solver | una variable congelada y su restricción, para siempre | nada: en el siguiente paso, la limpieza elimina el átomo |

En un bucle de cientos de pasos, liberar mantiene el solver limpio. Por ejemplo, en un pasillo de 12 casillas (plan de 11 pasos), al terminar el bucle quedan 101 átomos instanciados si liberas y 112 si asignas falso: los once `query(t)` antiguos siguen ahí, junto con sus restricciones. Además, “nunca más” es justo lo que necesitas, porque ese instante no volverá a ser el último.

### La trampa de no hacer nada

Si te olvidas de las dos cosas, `query(0)` se queda en verdadero. En la vuelta 1 el solver exige la meta en el instante 0 **y** en el instante 1; en la vuelta 2, en 0, 1 y 2… Si el robot no empieza en la meta, todas las vueltas son insatisfacibles y el bucle llega al máximo sin encontrar nada. No hay error ni aviso; simplemente, `None`.

## El bucle, paso a paso

```text
 t = 0   ground base, check(0)       assign query(0)=T   solve → UNSAT   release query(0)
 t = 1   ground step(1), check(1)    assign query(1)=T   solve → UNSAT   release query(1)
 t = 2   ground step(2), check(2)    assign query(2)=T   solve → SAT     ← plan de 2 pasos
```

En la vuelta 0 no hay `step(0)`: el instante 0 es el estado inicial, definido en `base`. A partir de ahí, cada vuelta añade un paso y su comprobación.

## Por qué esto respeta las reglas del multi-shot

Recuerda las dos reglas de `program-parts`: un átomo recibe todas sus reglas en un mismo paso, y un átomo usado antes de existir se da por falso. El patrón incremental las cumple porque **el tiempo solo mira hacia atrás**:

```asp
at(X+DX,Y+DY,t) :- at(X,Y,t-1), move(D,t), dir(D,DX,DY).
```

- `at(…,t)` y `move(…,t)` se definen en el paso `t`, y solo en él.
- `at(…,t-1)` aparece en el cuerpo, pero se definió en el paso anterior, que ya existe.
- Nada en `step(t)` menciona `t+1`, que todavía no existe.

Si una regla mirara hacia delante, estarías usando átomos antes de definirlos, y gringo los daría por falsos sin avisar. `stay(t) :- at(X,Y,t), at(X,Y,t+1).` desaparecería, porque su cuerpo nunca se cumple. `:- at(X,Y,t), not at(X,Y,t+1).` haría algo peor: como `not at(X,Y,t+1)` se cumple siempre, quedaría reducida a `:- at(X,Y,t).` En los problemas incrementales, el tiempo tiene que fluir en una sola dirección.

## Instanciar varios pasos de una vez

A veces sabes que el plan tendrá al menos `k` pasos, por ejemplo porque la distancia mínima a la meta es `k`. No tiene sentido resolver los horizontes 0 a `k−1`, y tampoco hace falta instanciarlos uno a uno:

```python
ctl.ground(parts_for_step(0) + parts_for_step(1) + ... + parts_for_step(k - 1))
```

Una sola llamada a `ground` con todas esas partes forma un único paso. Los `query(t)` de esos instantes se quedan con su valor por defecto, falso, así que sus restricciones no actúan. La tarea 4 te pide exactamente esto.

## clingo ya trae este bucle… a medias

El ejecutable `clingo` nativo incluye este mismo bucle. Basta con escribir `#include <incmode>.` en el programa y respetar los nombres `base`, `step(t)`, `check(t)` y `query(t)`. Se controla con las constantes `imin`, `imax` e `istop`.

Pero con el paquete de pip 5.8, `python -m clingo` acepta la directiva y **no** ejecuta el bucle: hace una sola llamada a `solve` sobre `base` y termina. Esto se ha comprobado. Desde la API de Python, el bucle es cosa tuya. Tampoco es mala noticia: escribirlo te permite decidir cuándo parar, qué registrar en cada vuelta y cómo decodificar el plan.

## Decodificar el plan

El modelo trae átomos como `move(right,2)`. Para devolver una lista de movimientos ordenada por tiempo:

```python
atom = clingo.parse_term("move(right,2)")
atom.match("move", 2)         # True
direction, time = atom.arguments
direction.name                # 'right'
time.number                   # 2
```

No ordenes las cadenas: `"move(right,10)"` va antes que `"move(right,2)"` en orden alfabético. Ordena por el número.

## Errores frecuentes

| síntoma | causa |
|---|---|
| nunca encuentra plan, aunque exista | no liberas ni pones a falso `query(t)` tras un UNSAT |
| `RuntimeError: redefinition of atom` | instancias `step(t)` dos veces, o creas el bucle con partes que se solapan |
| encuentra planes más largos de lo necesario | empiezas en un horizonte mayor que el mínimo, o te saltas la vuelta 0 |
| el bucle es lento con horizontes grandes | creas un `Control` nuevo en cada vuelta |
| el plan sale desordenado | ordenaste por cadena en vez de por el instante |
| una regla que mira a `t+1` no hace nada | el átomo de `t+1` no existía al instanciarla |

## Para seguir

- *Multi-shot ASP solving with clingo* (Gebser, Kaminski, Kaufmann, Schaub, 2019) desarrolla este patrón y su semántica: <https://arxiv.org/abs/1705.09811>
- El repositorio de clingo trae ejemplos de resolución incremental en `examples/clingo`: <https://github.com/potassco/clingo/tree/master/examples/clingo>
- Referencia de `Control`: <https://potassco.org/clingo/python-api/5.8/clingo/control.html>
- Experimento recomendado: cambia el `release_external` por `assign_external(query, False)` y compara el número de átomos de `ctl.symbolic_atoms` al final de un plan largo.
