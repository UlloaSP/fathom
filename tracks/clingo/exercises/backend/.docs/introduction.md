# El backend

Todo lo que has hecho hasta ahora pasa por texto. Escribes un programa ASP como cadena, gringo lo analiza, lo instancia y entrega el resultado a clasp. Pero a veces el texto sobra. Si tus datos ya están en Python y sabes exactamente qué reglas ground quieres, convertirlos a texto solo para que gringo los vuelva a desmontar es trabajo inútil, y a veces lento. El **backend** te deja escribir directamente en el mismo sitio donde escribe gringo: el programa ground que recibe el solver.

## Dónde encaja

```text
            texto ASP                                   
  add/load ──────────▶ gringo ──┐                      
                                │   programa ground     
                                ├──────────────────────▶ clasp
  ctl.backend() ────────────────┘   (átomos numerados,
   add_atom, add_rule, ...           reglas sobre números)
```

El backend no es un atajo para escribir ASP: es el **formato intermedio** entre el grounder y el solver. Allí no hay variables, ni predicados, ni nombres. Hay **átomos numerados** (enteros positivos) y reglas sobre esos números. Los nombres (`p(1)`, `color(red)`) son una tabla aparte que dice qué número corresponde a cada símbolo y cuáles deben mostrarse en los modelos.

Esto tiene una consecuencia directa: el backend no hace **ningún** trabajo de grounding. Si quieres el equivalente de `reach(Y) :- reach(X), edge(X,Y).`, tienes que escribir tú cada instancia, una por arista. Eso es justamente la tarea 2.

## Abrir el backend

```python
with ctl.backend() as backend:
    a = backend.add_atom(clingo.Function("a"))
    b = backend.add_atom(clingo.Function("b"))
    backend.add_rule([a, b], choice=True)        # { a; b }.
```

El `with` no es decorativo. Al entrar, clingo abre un paso del programa ground (`clingo_backend_begin` en la API de C); al salir, lo cierra y se lo entrega al solver (`clingo_backend_end`). Fuera de ese intervalo, el backend está a medio funcionar, lo que es peor que no funcionar:

```python
backend = ctl.backend()            # sin with
x = backend.add_atom(Function("x"))  # funciona: solo toca la tabla de átomos
backend.add_rule([x])              # RuntimeError: backend not available
```

`add_atom` responde porque solo consulta la tabla de símbolos, pero cualquier regla falla. Y lo mismo ocurre si guardas el objeto y lo reutilizas después del `with`. Usa siempre un bloque `with` y no saques el objeto de él.

## Átomos y literales

`add_atom` devuelve un entero: el **átomo del programa** que representa ese símbolo.

```python
with ctl.backend() as backend:
    a = backend.add_atom(Function("a"))    # 1
    b = backend.add_atom(Function("b"))    # 2
    backend.add_atom(Function("a"))        # 1 otra vez
    h = backend.add_atom()                 # 3, sin símbolo
```

- Pedir dos veces el mismo símbolo devuelve el **mismo** número. Si el símbolo ya existía porque lo produjo el grounding de un programa de texto, también obtienes su número.
- `add_atom()` sin argumento crea un **átomo auxiliar** sin nombre. No aparece en los modelos ni en `symbolic_atoms`. Sirve para conceptos intermedios que no quieres mostrar, como “se han elegido suficientes elementos”.
- Un átomo con símbolo se añade a la salida: aparecerá en `model.symbols(shown=True)`, salvo que el programa de texto tenga un `#show p/n` que lo excluya (ver más abajo).

En los cuerpos se usan **literales**: el número del átomo para el literal positivo y su negativo para la negación por defecto. `-a` significa `not a`. Las cabezas solo admiten átomos positivos: un literal negativo en la cabeza da un `OverflowError` (`can't convert negative number to unsigned`), porque la API de C espera ahí enteros sin signo.

## El repertorio

| método | equivale a | notas |
|---|---|---|
| `add_rule(head, body=[], choice=False)` | una regla normal, disyuntiva o de elección | cabeza vacía = restricción; cuerpo vacío = hecho |
| `add_weight_rule(head, lower, body, choice=False)` | `h :- lower #sum { w,l : l }.` | `body` es una lista de `(literal, peso)` |
| `add_minimize(priority, literals)` | `#minimize { w@p : l }.` | `literals` es una lista de `(literal, peso)` |
| `add_external(atom, value=TruthValue.False_)` | `#external a.` | valor inicial `True_`, `False_` o `Free` |
| `add_assume(literals)` | suposiciones | solo para la **siguiente** llamada a `solve` |
| `add_project(atoms)` | `#project a.` | requiere `--project` |
| `add_heuristic(atom, type_, bias, priority, condition)` | `#heuristic a : c. [b@p, t]` | requiere `--heuristic=Domain` |
| `add_acyc_edge(u, v, condition)` | `#edge (u,v) : c.` | restricciones de aciclicidad |
| `add_theory_*` | átomos de teoría | nivel 9 |

### Reglas normales, disyuntivas y de elección

```python
backend.add_rule([h], [a, -b])          # h :- a, not b.
backend.add_rule([], [a, b])            # :- a, b.
backend.add_rule([a])                   # a.
backend.add_rule([a, b])                # a | b.        (disyunción)
backend.add_rule([a, b], choice=True)   # { a; b }.
```

Cuidado con la cuarta línea: una cabeza con varios átomos **sin** `choice=True` es una disyunción, no una elección. Con `choice=True` cada átomo puede ser verdadero o falso libremente.

### Reglas de peso

`add_weight_rule([h], lower, [(l1, w1), (l2, w2), ...])` hace verdadero `h` cuando la suma de los pesos de los literales verdaderos es al menos `lower`. Los literales pueden ser negativos:

```python
backend.add_weight_rule([h], 2, [(x0, 1), (-x1, 1)])   # h :- 2 #sum { 1: x0; 1: not x1 }.
```

Para imponer “al menos k” no basta con la regla de peso, porque esta solo **define** `h`. Hace falta además una restricción que obligue a `h`: `add_rule([], [-h])`, es decir, `:- not h.` Este patrón de átomo auxiliar más restricción es la forma en que gringo traduce los agregados con cotas, como verás en el ejercicio `observer`.

### Externos y suposiciones

```python
with ctl.backend() as backend:
    e = backend.add_atom(Function("e"))
    y = backend.add_atom(Function("y"))
    backend.add_external(e)               # #external e.  (inicialmente falso)
    backend.add_rule([y], [e])
ctl.assign_external(e, True)              # por número...
ctl.assign_external(Function("e"), None)  # ...o por símbolo; None = libre
```

Un detalle sorprendente: `ctl.symbolic_atoms[Function("e")].is_external` devuelve `False` para un externo declarado desde el backend, aunque `assign_external` lo trate como externo. `is_external` solo refleja los `#external` que vio el grounder.

`add_assume` añade suposiciones que solo valen para **la siguiente** llamada a `solve`. En la segunda llamada ya no están:

```python
backend.add_assume([x0, -x1])
ctl.solve(...)    # solo modelos con x0 y sin x1
ctl.solve(...)    # todos los modelos otra vez
```

### Proyección

`add_project([a])` declara que dos modelos que coinciden en `a` cuentan como el mismo. Pero no tiene efecto salvo que actives la proyección con `Control(["--project"])`. Lo mismo vale para `#project` escrito en texto.

## Mezclar texto y backend

Puedes hacer el grounding de un programa de texto y después añadir reglas con el backend sobre los mismos átomos. Para eso necesitas el número de cada átomo, y ahí entra `symbolic_atoms`, del nivel anterior:

```python
ctl.add("{a; b}. c :- a.")
ctl.ground()
lit = ctl.symbolic_atoms[Function("c")].literal
with ctl.backend() as backend:
    backend.add_rule([], [lit])           # :- c.
```

Dos detalles importantes:

- `ctl.symbolic_atoms[sym]` devuelve `None` si el átomo no existe en el programa ground. Un átomo que gringo eliminó porque no podía ser verdadero no tiene número. Comprueba antes de usarlo.
- Los hechos también tienen número. Prohibir un hecho con `:- p(2).` deja el programa sin modelos, como cabría esperar.

### El backend y `#show`

Si el programa de texto contiene `#show a/0.`, un átomo `z` que añadas desde el backend será verdadero pero **no** aparecerá en `symbols(shown=True)`: el filtro de `#show` por firmas también se aplica a él. Lo verás con `symbols(atoms=True)`. Sin ningún `#show` en el texto, los átomos con símbolo del backend se muestran normalmente.

## Lo que el backend no comprueba

El backend confía en ti. `add_rule([5])` sobre un `Control` vacío funciona aunque nunca hayas creado el átomo 5: el solver lo trata como un átomo auxiliar más. Un número equivocado no da error; da un programa distinto del que querías. Guarda siempre los números que devuelve `add_atom` en variables con nombre y no los escribas a mano.

## Errores frecuentes

| síntoma | causa |
|---|---|
| `RuntimeError: backend not available` | usaste el backend sin `with` o después de cerrarlo |
| `OverflowError: can't convert negative number to unsigned` | pusiste un literal negativo en la cabeza |
| `{a; b}` se comporta como una disyunción | olvidaste `choice=True` |
| “al menos k” no restringe nada | la regla de peso define el auxiliar, pero falta `:- not aux.` |
| `AttributeError: 'NoneType' object has no attribute 'literal'` | el átomo no existe en el programa ground |
| las suposiciones solo funcionan una vez | `add_assume` vale para la siguiente llamada a `solve` |
| `add_project` no proyecta | falta `--project` |
| un átomo del backend no aparece en el modelo | el texto tiene un `#show p/n` que lo filtra |

## Para seguir

- Referencia de `clingo.backend`: <https://potassco.org/clingo/python-api/5.8/clingo/backend.html>
- El formato intermedio de clingo (*aspif*), que el backend escribe en memoria: *Gebser et al., “Theory Solving Made Easy with Clingo 5”*, donde se define el formato.
- Experimento: ejecuta `python -m clingo --output=intermediate` sobre un programa pequeño. Las líneas numéricas que ves son exactamente las llamadas que harías con el backend.
