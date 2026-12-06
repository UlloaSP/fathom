# Pistas

## General

- Lee los átomos de teoría solo mientras su `Control` existe, y conviértelos enseguida a `str` e `int`.
- `x - y <= c` es la arista `y → x` con peso `c`.

## 1. Leer un átomo

- `atom.elements[0].terms[0]` es el término `x - y`: tipo `TheoryTermType.Function`, nombre `"-"`, dos argumentos.
- `op, bound = atom.guard`.
- Para la constante, una función recursiva: si `bound.type == TheoryTermType.Number`, devuelve `bound.number`; si es la función `-` con un argumento, devuelve el opuesto del argumento.

## 2. Buscar ciclos negativos

- Haz `|V| + 1` rondas como mucho. Si una ronda no cambia nada, termina.
- Guarda `pred[v] = (u, tag)` en cada relajación y recuerda el último nodo que cambió.
- Para extraer el ciclo: retrocede `|V|` veces desde ese nodo; luego recorre `pred` recogiendo etiquetas hasta volver al nodo de partida.
- Un autolazo `("a", "a", -1, t)` es un ciclo de una arista.

## 3. El propagador

- `atom.term.name == "diff"` filtra los átomos.
- `init.solver_literal(atom.literal)` y `init.add_watch(lit)`.
- `self.values = [None] * init.number_of_threads`.
- La cláusula: `[-lit for lit in set(ciclo)]`.
- Para el desplazamiento: `low = min(valores.values())` y resta `low` a todos. Las variables sin aristas activas valen 0 antes de desplazar.

## 4. Resolver

- `model.thread_id` dice qué hilo encontró el modelo.
- Copia el diccionario con `dict(...)` dentro de `on_model`.
- `sorted(resultados, key=lambda par: par[0])`.
