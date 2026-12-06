# Colorear grafos de ida y vuelta

Este es el primer ejercicio de práctica del track. No introduce funciones nuevas de la API: junta lo que ya sabes de `Control`, `SolveResult` y símbolos en el patrón que vas a repetir en casi cualquier aplicación que use clingo. Datos de Python entran, se convierten en hechos, clingo resuelve, y los modelos vuelven convertidos en datos de Python.

```text
  dict de Python ──▶ hechos ASP ──▶ Control ──▶ modelos ──▶ list[dict] de Python
     (grafo)        (instancia)   + codificación   (símbolos)     (coloreados)
       ▲                                                              │
       └──────────────── el mismo tipo de valores ────────────────────┘
```

El problema de fondo, el coloreado de grafos, es deliberadamente sencillo. La codificación ya está escrita y ocupa tres líneas. Lo que se practica aquí es todo lo que la rodea, que es donde se concentran los errores reales.

## El problema

Dado un grafo y una paleta de colores, asigna a cada nodo un color de forma que dos nodos unidos por una arista nunca compartan color. La codificación que te dan:

```asp
1 { assign(N,C) : color(C) } 1 :- node(N).
:- edge(U,V), assign(U,C), assign(V,C).
#show assign/2.
```

La primera regla elige exactamente un color por nodo. La restricción prohíbe que los extremos de una arista coincidan. `#show` deja visible solo la asignación.

## Instancia y codificación

La separación entre **codificación** (las reglas del problema, fijas) e **instancia** (los hechos de un caso concreto, variables) es la convención central de ASP. Tu código Python solo produce la instancia; la codificación es una constante.

Esta separación tiene una ventaja práctica: puedes depurar las dos mitades por separado. Si un coloreado sale mal, primero miras si los hechos son los que esperabas, y solo después sospechas de las reglas. Los tests de la tarea 1 hacen precisamente eso: comprueban los hechos que generas sin resolver nada.

Para ver qué hace gringo con ambas mitades juntas, puedes usar `python -m clingo --text`. Con dos nodos `a` y `b`, una arista y dos colores, el resultado es este:

```text
edge(a,b).
node(a).
node(b).
color(r).
color(g).
#delayed(1).
#delayed(2).
:-assign(b,r),assign(a,r).
:-assign(b,g),assign(a,g).
#delayed(1) <=> 1<=#count{0,assign(a,r):assign(a,r);0,assign(a,g):assign(a,g)}<=1
#delayed(2) <=> 1<=#count{0,assign(b,r):assign(b,r);0,assign(b,g):assign(b,g)}<=1
#show assign/2.
```

Los hechos pasan tal cual. La restricción se ha instanciado una vez por arista y color. Cada regla de elección se ha convertido en un agregado de conteo. El tamaño del programa ground crece como nodos × colores (los átomos `assign`) más aristas × colores (las restricciones). Eso es lo que llega a clasp.

## Ida: de Python a hechos

### Qué valores admitir

En este ejercicio los nodos y los colores pueden ser enteros, cadenas o tuplas de esos mismos tipos. La conversión es la de `building-symbols`, sin `Term`:

| Python | símbolo |
|---|---|
| `int` | `Number` |
| `str` | `String` |
| `tuple` | `Tuple_` |

Que un nodo `"a"` se convierta en el símbolo `"a"` y no en la constante `a` es lo que permite nodos como `"Nueva York"` o `'nodo "raro"'` sin ningún tratamiento especial. Los tests incluyen nombres así a propósito.

### Qué hechos generar

Tres predicados:

```asp
node(N).      % un hecho por nodo, sin repetir
edge(U,V).    % un hecho por cada vecino que aparece en la lista de U
color(C).     % un hecho por color de la paleta
```

El grafo llega como un diccionario de listas de adyacencia: `{"a": ["b", "c"], "b": ["c"]}`. Dos detalles de esta representación:

1. **Un nodo puede aparecer solo como vecino.** En el ejemplo, `"c"` no es una clave del diccionario, pero es un nodo y necesita su `node("c")`. Si lo olvidas, la regla de elección no le asigna color y el coloreado devuelto queda incompleto. Ningún error lo delata.
2. **Un nodo aislado es una clave con lista vacía**, como `{"solo": []}`. Necesita su `node` aunque no tenga aristas.

¿Y si una arista aparece en los dos sentidos, `a → b` y `b → a`? No pasa nada: gringo trata los hechos como conjunto, así que un hecho repetido no cambia los modelos. Puedes generar duplicados sin miedo, aunque deduplicar en Python mantiene el programa más pequeño.

### Generar el texto

Con un símbolo bien construido, el hecho es su `str` más un punto:

```python
f"{Function('edge', [to_symbol(u), to_symbol(v)])}."
```

Nunca formatees los valores directamente en el texto. Con un nodo llamado `'x"). color(9). node("y'`, un f-string del tipo `f'node("{n}").'` añadiría un color nuevo a la paleta. Los tests lo comprueban.

## Vuelta: de modelos a Python

### Decodificar un modelo

Dentro de `on_model`, cada átomo visible es un `assign(N,C)`. Para convertirlo:

```python
for atom in model.symbols(shown=True):
    if atom.match("assign", 2):
        node, color = atom.arguments
        coloring[from_symbol(node)] = from_symbol(color)
```

`match` protege el decodificador frente a cambios en `#show`: si mañana alguien muestra también otro predicado, el código lo ignora en lugar de romperse al desempaquetar.

`from_symbol` es la inversa exacta de `to_symbol`: `Number` → `int`, `String` → `str`, tupla → `tuple`. La prueba de que la ida y la vuelta son coherentes es que los valores que salen son idénticos, en tipo y contenido, a los que entraron. El test más revelador usa un grafo con los nodos `1` y `"1"`: si en algún punto conviertes con `str` o comparas cadenas, los dos nodos colapsan en uno.

Todo esto ocurre dentro del callback. El diccionario que construyes contiene solo valores de Python y puede salir de `on_model` sin peligro; el `Model`, no.

### Casos límite que conviene razonar

| caso | modelos | por qué |
|---|---|---|
| grafo vacío `{}` | uno, `{}` | sin nodos no hay nada que elegir ni que violar |
| nodos pero paleta vacía | ninguno | `1 { ... } 1` exige un color y no hay ninguno |
| bucle `{"a": ["a"]}` | ninguno | `edge(a,a)` hace que `assign(a,C)` choque consigo mismo |
| triángulo con dos colores | ninguno | el clásico grafo que necesita tres |

Fíjate en la diferencia entre “un modelo vacío” (`[{}]`) y “ningún modelo” (`[]`). Es la misma distinción que en `hello-control`, ahora con consecuencias: un grafo vacío sí es coloreable.

## Simetrías: por qué hay tantos coloreados

Un triángulo con tres colores tiene seis coloreados, uno por cada forma de repartir los tres colores entre los tres nodos. En general, si un coloreado usa `k` colores distintos, cualquier permutación de esos colores produce otro coloreado igual de válido. Para clasp son modelos distintos.

Esto tiene dos consecuencias:

- **Enumerar todo crece muy deprisa.** Un grafo de 20 nodos sin aristas con 3 colores tiene 3²⁰, unos 3,5 millones de coloreados. Usa `limit` siempre que no necesites el total.
- **Probar que algo no tiene solución es caro.** Para demostrar que no existe un coloreado, clasp tiene que descartar también todas las variantes simétricas. Las técnicas de *symmetry breaking*, como fijar el color del primer nodo, reducen ese trabajo. La tarea 3 te da una forma de hacerlo desde fuera: fijar colores con un coloreado parcial.

## Fijar parte de la solución

La tarea 3 pide completar un coloreado parcial. La idea es añadir a la instancia unos hechos `fixed(N,C)` y una restricción que obligue a respetarlos:

```asp
fixed(1,"g").
:- fixed(N,C), not assign(N,C).
```

Esa restricción no está en `ENCODING` porque solo tiene sentido en esta tarea. Puedes añadirla con otra llamada a `add` sobre el mismo `Control`: todo lo añadido a la parte `base` se instancia junto.

Los hechos `fixed` son también datos de Python convertidos en texto, así que pasan por los mismos símbolos que el resto. Un nodo hostil en el coloreado parcial no debe poder fijar colores que no le corresponden.

Antes de resolver, valida que cada nodo del coloreado parcial existe y que cada color pertenece a la paleta. Sin esa validación, un nodo inexistente produciría un `UNSAT` silencioso, y quien llama a tu función no sabría si su coloreado parcial es imposible o si tiene una errata.

## El número cromático

El número cromático de un grafo es el menor `k` tal que el grafo admite un coloreado con `k` colores. La forma directa de calcularlo es probar `k = 0, 1, 2, …` y quedarse con el primero que sea satisfacible. Para cada `k` solo hace falta saber si existe **un** coloreado, así que basta con un modelo.

El límite superior es el número de nodos: con un color distinto por nodo, cualquier grafo sin bucles es coloreable. Si llegas a ese número sin éxito, el grafo tiene un bucle y no existe coloreado posible.

Este bucle crea un `Control` nuevo en cada iteración y repite el grounding entero cada vez, aunque de un `k` al siguiente solo cambia un hecho `color`. En el nivel 4 verás cómo hacerlo con un único `Control` que crece paso a paso, sin repetir trabajo. Aquí la versión ingenua es suficiente.

## Errores frecuentes

| síntoma | causa |
|---|---|
| un coloreado no incluye todos los nodos | faltan los `node` de los nodos que solo aparecen como vecinos |
| el nodo `1` y el nodo `"1"` se mezclan | conviertes con `str` en algún punto de la ida o de la vuelta |
| aparecen colores que nadie pasó | formateaste un nodo con un f-string y se inyectó un hecho |
| `ValueError: not enough values to unpack` | desempaquetaste los argumentos de un átomo que no era `assign/2` |
| `[]` en lugar de `[{}]` para el grafo vacío | confundes “no hay modelos” con “el modelo está vacío” |
| el número cromático tarda muchísimo | enumeras todos los coloreados en lugar de pedir uno |
| un coloreado parcial con errata da `None` | no validaste nodos y colores antes de resolver |

## Para seguir

- Referencia de `clingo.solving.Model`: <https://potassco.org/clingo/python-api/5.8/clingo/solving.html>
- Referencia de `clingo.symbol`: <https://potassco.org/clingo/python-api/5.8/clingo/symbol.html>
- Experimento recomendado: mide cuánto tarda `colorings` en contar los coloreados de una rejilla de 4×4 con 3 colores y después añade un hecho que fije el color de una esquina. Compara el número de modelos y el tiempo.
