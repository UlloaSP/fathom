# Lógica de diferencias

Este es el ejercicio de cierre del nivel de propagadores. Vas a ampliar el lenguaje de clingo con una restricción nueva, `&diff{ x - y } <= c`, y a resolverla con un propagador propio. Es, en pequeño, lo que hace **clingo-dl**, el sistema de Potassco para planificación y scheduling.

Aquí se juntan tres piezas que ya conoces por separado: una gramática `#theory` (nivel 9), la lectura de átomos de teoría en `init` y un `check` que rechaza asignaciones con una explicación precisa. Lo nuevo es el algoritmo del medio y la forma de sacar valores del propagador al modelo.

## Por qué no basta con ASP

Una restricción de diferencias dice que la distancia entre dos variables enteras está acotada:

```text
s(b) - s(a) <= -3        «b empieza al menos 3 unidades después que a»
```

Se puede escribir en ASP puro si las variables tienen un dominio:

```asp
time(0..1000).
1 { start(T,V) : time(V) } 1 :- task(T).
:- start(a,VA), start(b,VB), VB - VA > -3.
```

Pero la última regla se instancia para cada par de valores: un millón de instancias por cada par de tareas. Con horizontes de horas en segundos, el grounding no termina. La lógica de diferencias evita el problema entero: los valores nunca se instancian, porque un propagador razona sobre las restricciones directamente.

## La gramática

El esqueleto ya viene en tu plantilla:

```asp
#theory dl {
    constant { - : 1, unary };
    diff_term { - : 1, binary, left };
    &diff/0 : diff_term, {<=}, constant, any
}.
```

Línea a línea:

- `constant` es un tipo de término que admite el operador `-` unario con prioridad 1. Sirve para escribir `-3`.
- `diff_term` admite `-` binario, asociativo por la izquierda. Sirve para escribir `x - y`.
- `&diff/0` declara el átomo: sin argumentos propios (`/0`), con elementos de tipo `diff_term`, un único operador de guarda `<=` cuyo lado derecho es una `constant`, y `any`, que permite usarlo tanto en la cabeza como en el cuerpo de una regla.

### Trampa: los términos de teoría no se evalúan

Esto falla:

```asp
&diff{ s(T) - zero } <= M - D :- task(T,D), deadline(M).
```

```text
error: missing definition for operator:
  -
```

En un término de teoría, `M - D` no es una resta: es un árbol con el operador `-` binario, y el tipo `constant` solo define el `-` unario. Las variables sí se sustituyen al hacer grounding, pero la aritmética no se calcula. La solución es calcular en el cuerpo:

```asp
&diff{ s(T) - zero } <= B :- task(T,D), deadline(M), B = M - D.
```

El caso contrario también sorprende: con `T = 2`, el término `-T` no llega como el número `-2`, sino como la función `-` aplicada a `2`. Tu código tiene que tratar el `-` unario.

## Leer un átomo `&diff`

Tras el grounding, cada instancia es un `TheoryAtom`. Para `&diff{ s(a) - s(b) } <= -3`:

```text
atom.term                       diff            (TheoryTerm de tipo Symbol)
atom.elements                   [TheoryElement]
atom.elements[0].terms          [TheoryTerm]
  └─ .type                      Function
  └─ .name                      "-"
  └─ .arguments                 [s(a), s(b)]
atom.guard                      ("<=", TheoryTerm)
  └─ guard[1].type              Function
  └─ guard[1].name              "-"
  └─ guard[1].arguments         [3]             (TheoryTerm de tipo Number)
atom.literal                    literal de programa
```

`str(term)` da la representación textual, que es una buena clave para las variables: `"s(a)"`, `"zero"`.

### Trampa: un `TheoryAtom` no sobrevive a su `Control`

Los objetos `TheoryAtom`, `TheoryElement` y `TheoryTerm` son vistas sobre memoria del `Control`. Si el `Control` se libera, acceder a ellos tumba el proceso, igual que un `Model` fuera de su callback:

```python
def atoms(program):
    ctl = clingo.Control()
    ctl.add(THEORY + program)
    ctl.ground()
    return list(ctl.theory_atoms)     # ctl muere al salir de la función

parse_diff(atoms("&diff{ a - b } <= 4.")[0])   # fallo de segmentación
```

Los tests del ejercicio guardan una referencia al `Control` precisamente por esto. En el propagador no hay problema: lees los átomos en `init`, que es además el último momento en que están disponibles, y conviertes todo a tipos de Python.

## De restricciones a un grafo

La observación que hace manejable la lógica de diferencias: un conjunto de restricciones `x - y <= c` es un **grafo con pesos**.

```text
x - y <= c    ⇔    x <= y + c    ⇔    arista  y ──c──▶ x
```

Si `d(v)` es la distancia más corta desde algún origen hasta `v`, se cumple `d(x) <= d(y) + c` para toda arista: es la desigualdad triangular de los caminos mínimos. Así que **las distancias más cortas son una solución**. El conjunto de restricciones es satisfacible si y solo si las distancias más cortas existen, es decir, si y solo si el grafo **no tiene ciclos de peso negativo**.

Un ejemplo con tres tareas:

```text
restricciones                  aristas
a - b <= -3                    b ──(-3)──▶ a
b - c <= -2                    c ──(-2)──▶ b
c - a <=  4                    a ──( 4)──▶ c

ciclo a → c → b → a:  4 + (-2) + (-3) = -1  < 0   →  inconsistente
```

Lo leemos así: `a` debe ir 3 antes que `b`, `b` 2 antes que `c`, así que `a` va al menos 5 antes que `c`; pero `c - a <= 4` exige que la distancia sea como mucho 4. Imposible, y el ciclo negativo es exactamente la explicación.

## Bellman-Ford con fuente virtual

Para buscar ciclos negativos en todo el grafo, no solo en lo alcanzable desde un nodo, se añade una **fuente virtual** con una arista de peso 0 a cada nodo. En la práctica basta con empezar con todas las distancias a 0:

```text
dist[v] = 0 para todo v
repetir |V| veces:
    para cada arista (u, v, w):
        si dist[u] + w < dist[v]:
            dist[v] = dist[u] + w
            pred[v] = (u, arista)
    si en esta ronda no cambió nada: no hay ciclo negativo; dist es solución
si la ronda |V| todavía cambió algo: hay un ciclo negativo
```

Para **extraer** el ciclo, parte del último nodo que cambió y retrocede `|V|` veces por `pred`: así caes seguro dentro del ciclo (el nodo que cambió puede estar en una cola que lleva a él). Desde ahí, recorre `pred` hasta volver al mismo nodo y recoge las aristas.

El coste es `O(|V|·|E|)` por llamada. Para este ejercicio sobra. clingo-dl usa algoritmos incrementales que reaprovechan el trabajo entre llamadas.

## El propagador

```text
init                                       check (asignación total)
─────────────────────────────────────      ─────────────────────────────────────────
para cada átomo &diff:                     aristas activas = las de literal verdadero
  (x, y, c) = parse_diff(átomo)            ciclo = Bellman-Ford(activas)
  lit = solver_literal(átomo.literal)      si hay ciclo:
  arista (y, x, c, lit)                        add_clause([-lit de cada arista del ciclo])
  add_watch(lit)                               return
                                           si no:
                                               guardar valores para este hilo
```

Detalles que importan:

- **La cláusula es el ciclo.** Las aristas del ciclo, juntas, son contradictorias: al menos una tiene que desactivarse. Es una explicación mínima y precisa, y clasp la aprenderá. No añadas todas las aristas activas: podarías mucho menos.
- **Varios átomos pueden compartir literal.** Usa `set(...)` al construir la cláusula para no repetir literales.
- **Los átomos que son hechos** quedan en el literal siempre verdadero. Una cláusula como `[-1, -7]` es correcta: clasp la simplifica a `[-7]`.
- **Vigilar sin `propagate`.** Tu propagador no implementa `propagate`, pero `add_watch` congela los literales, que es justo lo que necesitas para escribir cláusulas sobre ellos.

## Sacar los valores al modelo

Los valores de las variables no son átomos: viven en tu propagador. Para devolverlos junto a cada modelo:

1. En `check`, cuando aceptas una asignación total, guarda los valores en `self.values[control.thread_id]`.
2. En `on_model`, lee `self.values[model.thread_id]`.

Funciona porque, en modo `Total`, clasp informa del modelo justo después de que `check` acepte esa asignación en ese hilo. Y tiene que ser por hilo: con `--parallel-mode`, otro hilo puede estar aceptando otro candidato mientras se informa del tuyo.

Las distancias más cortas desde la fuente virtual son valores ≤ 0. Desplazarlas para que el mínimo sea 0 da valores más legibles y no viola ninguna restricción, porque todas son diferencias. Si tu programa usa una variable `zero` con `&diff{ zero - s(T) } <= 0` para todas las tareas, `zero` será el mínimo y quedará exactamente en 0.

Copia el diccionario (`dict(...)`) al leerlo en `on_model`: el propagador lo sustituirá en la siguiente aceptación.

## Un problema real: una máquina, tres tareas

```asp
task(a,3). task(b,2). task(c,4).
deadline(9).
&diff{ zero - s(T) } <= 0 :- task(T,_).
&diff{ s(T) - zero } <= B :- task(T,D), deadline(M), B = M - D.
1 { before(X,Y); before(Y,X) } 1 :- task(X,_), task(Y,_), X < Y.
&diff{ s(X) - s(Y) } <= -D :- before(X,Y), task(X,D).
#show before/2.
```

ASP elige el orden de cada par; la lógica de diferencias comprueba que existe un horario. De las 8 combinaciones de `before`, dos son cíclicas (`a` antes que `b`, `b` antes que `c`, `c` antes que `a`) y el propagador las rechaza con el ciclo como explicación. Quedan 6 órdenes totales, y como 3 + 2 + 4 = 9, todos caben justos en el plazo. Con `deadline(8)`, ninguno cabe.

## Errores frecuentes

| síntoma | causa |
|---|---|
| `missing definition for operator: -` | aritmética dentro de un término de teoría |
| `ValueError` al convertir la guarda | olvidaste el `-` unario: `-3` es una función, no un número |
| fallo de segmentación al leer átomos de teoría | el `Control` ya no existe |
| aristas al revés: modelos que violan las restricciones | `x - y <= c` es la arista `y → x`, no `x → y` |
| se acepta un ciclo negativo | Bellman-Ford con una ronda de menos, o sin fuente virtual |
| bucle infinito al extraer el ciclo | empezaste a recorrer `pred` desde un nodo que no está en el ciclo |
| valores de un modelo que no cuadran con sus átomos | estado compartido entre hilos, o no copiaste el diccionario |

## Para seguir

- `clingo.theory_atoms`: <https://potassco.org/clingo/python-api/5.8/clingo/theory_atoms.html>
- `clingo.propagator`: <https://potassco.org/clingo/python-api/5.8/clingo/propagator.html>
- clingo-dl, la versión de producción de este ejercicio: <https://github.com/potassco/clingo-dl>
- Janhunen, Kaminski, Ostrowski, Schellhorn, Wanko, Schaub, *Clingo goes linear constraints over reals and integers* (TPLP 2017), y Cotton y Maler, *Fast and Flexible Difference Constraint Propagation for DPLL(T)* (SAT 2006), para la propagación incremental.
