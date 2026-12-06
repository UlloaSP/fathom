# Átomos externos

En `program-parts` viste dos limitaciones del multi-shot. Un átomo que todavía no tiene reglas se considera falso, y las reglas que dependen de él se simplifican y desaparecen. Y un átomo cuyas reglas ya pasaron por un `solve` no puede recibir reglas nuevas. Las dos impiden decir “este átomo todavía no está decidido; lo decidiré más tarde, desde fuera”.

`#external` sirve precisamente para eso. Declara un átomo sin reglas que el grounder **no** debe dar por falso, y cuyo valor controlas tú desde Python antes de cada `solve`. Es la pieza que convierte un `Control` en un sistema reactivo: instancias una vez y luego vas cambiando las entradas.

## El problema, otra vez

```asp
q :- p(2).
```

Si `p(2)` no tiene reglas cuando se instancia esta regla, gringo la elimina, porque su cuerpo nunca podrá cumplirse. Ahora:

```asp
#external p(2).
q :- p(2).
```

La directiva le dice al grounder que `p(2)` existe y que su valor llegará de fuera. La regla se conserva y el solver recibe un programa en el que `p(2)` es una variable más, que nadie define pero que alguien fijará.

```text
         sin #external                           con #external
  ┌───────────────────────┐              ┌───────────────────────────┐
  │ q :- p(2).            │              │ #external p(2).           │
  │                       │              │ q :- p(2).                │
  │ p(2) no tiene reglas  │              │                           │
  │   → falso             │              │ p(2) es una entrada       │
  │   → regla eliminada   │              │   → la regla se conserva  │
  └───────────────────────┘              │   → tú decides su valor   │
                                         └───────────────────────────┘
```

## La directiva

```asp
#external rain.                         % un átomo
#external light(1..3).                  % tres átomos
#external q(X) : p(X), X > 1.           % con condición
#external a. [true]                     % con valor inicial
```

- **Valor inicial.** Si no indicas nada, el externo empieza **falso**. Entre corchetes puedes elegir `true`, `false` o `free`. Existe también `[release]`, que en la práctica equivale a no declararlo: el átomo ni siquiera figura como externo en la tabla de átomos.
- **Condición.** La parte tras `:` se evalúa durante el grounding, como el cuerpo de una regla. Con `p(1..3)` como hechos, `#external q(X) : p(X), X > 1.` produce exactamente `q(2)` y `q(3)`. `q(1)` no existe.
- **Partes.** Un `#external` pertenece a la parte en la que aparece y se instancia con ella, igual que cualquier regla. Así se declaran externos con el parámetro de un paso, como `#external query(t).`, que usarás en `incremental-planner`.

## Los tres valores y el cuarto estado

`assign_external` acepta tres valores:

| valor | efecto en los modelos |
|---|---|
| `True` | el átomo es verdadero en todos los modelos |
| `False` | el átomo es falso en todos los modelos |
| `None` | **libre**: el solver puede hacerlo verdadero o falso, como una regla de elección |

Y `release_external` lo saca del juego para siempre:

```text
                  assign True / False / None
            ┌──────────────────────────────────┐
            ▼                                  │
     ┌─────────────┐   assign_external   ┌─────────────┐
     │   falso     │ ◀─────────────────▶ │  verdadero  │
     │ (inicial)   │                     │             │
     └─────┬───────┘                     └──────┬──────┘
           │ ▲        ┌─────────────┐           │
           │ └──────▶ │    libre    │ ◀─────────┘
           │          └──────┬──────┘
           │                 │
           └────────┬────────┘
                    ▼  release_external
             ┌───────────────┐
             │   liberado    │   falso para siempre;
             │ (ya no es     │   las asignaciones
             │  externo)     │   posteriores se ignoran
             └───────────────┘
```

Lo esencial es que **las asignaciones persisten**. Un `assign_external(rain, True)` sigue vigente en el segundo `solve`, en el tercero y en todos los siguientes, hasta que asignes otra cosa. No es un parámetro de `solve`, sino estado del `Control`.

```python
ctl = clingo.Control(["0"])
ctl.add("#external rain. wet :- rain.")
ctl.ground()

ctl.solve(on_model=print)                     # (modelo vacío)
ctl.assign_external(Function("rain"), True)
ctl.solve(on_model=print)                     # rain wet
ctl.solve(on_model=print)                     # rain wet  ← sigue vigente
ctl.assign_external(Function("rain"), None)
ctl.solve(on_model=print)                     # (vacío) y rain wet
ctl.release_external(Function("rain"))
ctl.solve(on_model=print)                     # (vacío)
ctl.assign_external(Function("rain"), True)   # sin efecto ni error
ctl.solve(on_model=print)                     # (vacío)
```

Fíjate en lo que ocurre entre `solve` y `solve`: no hay ningún `ground`. Cambiar un externo no toca el grounding, solo cambia lo que el solver da por fijado. Es barato, y además el solver conserva lo que aprendió en las búsquedas anteriores.

### Qué es un externo para el solver

Para clasp, un externo es una variable proposicional que nadie define y que **no puede eliminar** durante el preprocesado. Normalmente, una variable sin reglas se simplifica como falsa. Un externo se protege de esa simplificación porque su valor puede cambiar en la próxima llamada. Antes de cada búsqueda, clingo fija las variables externas con el valor que les hayas dado. Las libres se dejan como verdaderas variables de decisión.

## El silencio de `assign_external`

La documentación lo dice claramente: si el átomo no es externo, la función no tiene efecto. Y eso incluye todos estos casos, sin error ni aviso:

- el átomo no existe (`Function("snoww")`, con una errata);
- el átomo existe pero es un átomo normal, definido por reglas;
- el átomo fue liberado;
- el átomo era externo, pero un paso posterior le dio reglas.

Si necesitas detectar estos casos, compruébalo tú mirando la tabla de átomos:

```python
entry = ctl.symbolic_atoms[Function("rain")]
if entry is None or not entry.is_external:
    ...  # no es (o ya no es) un externo
```

`ctl.symbolic_atoms[símbolo]` devuelve `None` si el átomo no está instanciado. `is_external` deja de ser verdadero en cuanto lo liberas, y también cuando una regla lo define.

## La trampa de `TruthValue`

clingo tiene un enumerado `clingo.TruthValue` con los miembros `True_`, `False_`, `Free` y `Release`. Se usa en otras partes de la API (el backend, los observadores). Parece natural pasarlo aquí:

```python
ctl.assign_external(Function("rain"), TruthValue.False_)
```

Pero la firma es `assign_external(external, truth: bool | None)`. `TruthValue` es un `Enum` de Python, y los miembros de un `Enum` son siempre verdaderos en contexto booleano: `bool(TruthValue.False_)` vale `True`. Resultado comprobado con clingo 5.8: **`TruthValue.False_` y `TruthValue.Free` hacen que el átomo sea verdadero.** Pasa siempre `True`, `False` o `None`.

## Símbolo o literal

El primer argumento puede ser un `Symbol` o un **literal entero** del solver:

```python
lit = ctl.symbolic_atoms[Function("rain")].literal    # por ejemplo, 1
ctl.assign_external(lit, True)       # rain verdadero
ctl.assign_external(-lit, True)      # rain FALSO: el valor se invierte
```

Con un literal negativo, el valor asignado se aplica invertido: hacer verdadero `-lit` es hacer falso el átomo. `release_external(-lit)` libera el átomo igualmente.

¿Por qué usar literales? Porque dentro de un propagador (nivel 10) o con el backend (nivel 7) trabajarás con literales, no con símbolos. Y porque buscar un símbolo en la tabla tiene un coste; si cambias el mismo externo miles de veces, guardar su literal ahorra trabajo.

## Definir un externo más tarde

La regla de oro de `program-parts` dice que un átomo recibe todas sus reglas en un mismo paso. Los externos son **la excepción**: un átomo externo puede recibir reglas en un paso posterior. En ese momento deja de ser externo y pasa a ser un átomo normal, definido por esas reglas.

```python
ctl.add("""
#external light(1..2).
on(X) :- light(X).
#program fix(x).
light(x).
""")
ctl.ground()
ctl.ground([("fix", [Number(1)])])
# light(1) ya es un hecho: no es externo y on(1) es verdadero.
# light(2) sigue siendo externo.
```

Lo que hubieras asignado antes a `light(1)` deja de importar: a partir de ese paso manda su definición. Si el externo estaba asignado a verdadero y la regla nueva es una elección, el átomo vuelve a ser libre según esa regla.

Esto es lo que hace posible la planificación incremental: el paso `t` declara como externo algo que el paso `t+1` definirá.

Un detalle más: si en el **mismo** paso declaras un externo y le das una regla (`#external rain. rain :- cloud.`), gana la regla. El átomo no queda como externo y asignarle valor no tiene efecto.

## Externos y suposiciones

En `assumptions-and-cores` usaste `solve(assumptions=[...])`. Parecen lo mismo, pero no lo son:

| | externos | suposiciones |
|---|---|---|
| duración | persisten entre llamadas | valen para una sola llamada a `solve` |
| declaración | tienen que existir en el programa (`#external`) | sirve cualquier átomo instanciado |
| valor libre | sí (`None`): el solver elige | no: una suposición siempre fija un valor |
| para qué | entradas del sistema, pasos incrementales | preguntas del tipo “¿y si…?”, núcleos insatisfacibles |

Un externo libre amplía el espacio de modelos. Una suposición solo puede restringirlo.

## Errores frecuentes

| síntoma | causa |
|---|---|
| asignas un valor y nada cambia | el átomo no es externo: errata, átomo definido, liberado o fuera de la condición del `#external` |
| un externo parece verdadero aunque le asignaste `TruthValue.False_` | `assign_external` espera `bool` o `None`; el enumerado es *truthy* |
| el segundo `solve` arrastra el valor del primero | las asignaciones persisten; no se reinician en cada llamada |
| tras `release_external` no puedes recuperar el átomo | liberar es definitivo |
| con `-lit` el resultado sale al revés | con literales negativos el valor se invierte, a propósito |
| un externo deja de responder tras instanciar otra parte | esa parte le dio reglas y ya no es externo |

## Para seguir

- Referencia de `Control.assign_external` y `Control.release_external`: <https://potassco.org/clingo/python-api/5.8/clingo/control.html>
- Referencia de `SymbolicAtom.is_external` y `SymbolicAtom.literal`: <https://potassco.org/clingo/python-api/5.8/clingo/symbolic_atoms.html>
- *Multi-shot ASP solving with clingo* (Gebser, Kaminski, Kaufmann, Schaub, 2019), sección sobre externos y su semántica: <https://arxiv.org/abs/1705.09811>
- Experimento recomendado: declara `#external x. [free]` junto a `:- x.` y comprueba qué pasa al asignar `True`. Después prueba lo mismo con `solve(assumptions=[(Function("x"), True)])`.
