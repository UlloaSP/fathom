# Observadores

En el ejercicio anterior escribiste en el canal que une el grounder con el solver. Ahora vas a escucharlo. Un **observador** es un objeto que clingo avisa cada vez que algo entra en el programa ground: una regla, una regla de peso, un `#minimize`, un externo, un átomo visible. Es la forma de ver qué ha hecho realmente gringo con tu programa: cuántas reglas ha generado, qué ha simplificado y qué átomos auxiliares se ha inventado.

Si alguna vez te has preguntado por qué una codificación tarda tanto en el grounding, o por qué un agregado se comporta como lo hace, aquí está la respuesta.

## Dónde escucha

```text
  texto ──▶ gringo ──┐
                     ├──▶  [ observadores ]  ──▶  clasp (preprocesado ──▶ búsqueda)
  backend ───────────┘         ▲
                               └── ven exactamente esto: el programa ground
                                   antes de que clasp lo simplifique
```

El observador recibe el mismo flujo que produciría `python -m clingo --output=intermediate`: el formato intermedio, con átomos numerados. Ve tanto lo que viene de gringo como lo que añades con el backend. No ve lo que clasp hace después, como detectar átomos equivalentes o eliminar variables: eso ocurre ya dentro del solver.

## Registrar un observador

```python
class Spy(clingo.Observer):
    def rule(self, choice, head, body):
        print("rule", choice, list(head), list(body))

ctl = clingo.Control()
ctl.register_observer(Spy())
ctl.add("{a}. b :- a.")
ctl.ground()
```

Heredar de `clingo.Observer` no es obligatorio: clingo comprueba qué métodos tiene tu objeto y solo llama a esos. Un objeto cualquiera con un método `rule` funciona igual. Heredar sirve para documentar la intención y para que tu editor conozca las firmas.

Tres detalles del registro:

- Registra el observador **antes** de `ground`. Uno registrado después solo verá lo que ocurra a partir de ese momento.
- Puedes registrar varios. Todos reciben los mismos eventos.
- `register_observer(obs, replace=True)` hace que tu observador **sustituya** al solver: el programa ground llega a ti y a nadie más. Después, `solve` devuelve `UNKNOWN` sin modelos. Es útil para herramientas que solo quieren inspeccionar o traducir el programa a otro formato.

Si un método de tu observador lanza una excepción, se propaga desde `ground` como una excepción normal de Python. Aquí no ocurre lo que pasaba con el logger.

## Los eventos

| método | cuándo | argumentos |
|---|---|---|
| `init_program(incremental)` | una vez, al principio | `incremental` es `True` con `Control`: siempre es multi-shot |
| `begin_step()` | empieza un paso | |
| `rule(choice, head, body)` | una regla normal, disyuntiva, de elección, un hecho o una restricción | átomos de cabeza y literales de cuerpo |
| `weight_rule(choice, head, lower_bound, body)` | una regla con cuerpo de peso | `body` es una lista de `(literal, peso)` |
| `minimize(priority, literals)` | una sentencia de optimización por prioridad | lista de `(literal, peso)` |
| `external(atom, value)` | un `#external` | `TruthValue` inicial |
| `assume(literals)` | suposiciones | |
| `project(atoms)` | `#project` | |
| `heuristic(...)`, `acyc_edge(...)` | `#heuristic`, `#edge` | |
| `output_atom(symbol, atom)` | un átomo visible y su número | `atom == 0` si es un hecho |
| `output_term(symbol, condition)` | un término de `#show t : cuerpo.` | literales de la condición |
| `theory_term_*`, `theory_element`, `theory_atom*` | átomos de teoría | nivel 9 |
| `end_step()` | termina el paso | |

Las cabezas, los cuerpos y las condiciones llegan como listas de Python de enteros: puedes guardarlas sin copiarlas. El orden en que llegan las reglas tampoco es el de tu fichero, sino el orden en que gringo las instancia.

## Qué es un paso

Un paso no es una llamada a `ground`. Es **todo lo que llega al solver entre dos `solve`**:

```python
ctl.add("{a}.")
ctl.add("p", [], "{b}.")
ctl.ground()                 # begin_step, rule
ctl.ground([("p", [])])      # rule          ← mismo paso
ctl.solve()                  # end_step      ← el paso se cierra al resolver
```

`end_step` no se llama al terminar `ground`, sino cuando `solve` empieza y el programa acumulado se entrega al solver. Si haces el grounding de dos partes seguidas, ambas caen en el mismo paso. Si usas el backend después de un `solve`, se abre un paso nuevo. Esto importa en la tarea 4.

## Cómo traduce gringo tu programa

Leer el flujo de eventos enseña mucho sobre gringo. Algunas cosas que verás:

### Los hechos desaparecen de la salida

```asp
p(1..2). {r}. s :- r.
```

```text
rule(True,  [1], [])            ← {r}
rule(False, [2], [1])           ← s :- r
rule(False, [3], [])            ← p(1)
rule(False, [4], [])            ← p(2)
output_atom(p(1), 0)            ← ¡átomo 0!
output_atom(p(2), 0)
output_atom(r, 1)
output_atom(s, 2)
```

Los hechos llegan dos veces: como regla con cuerpo vacío sobre su número de átomo, y como `output_atom` con átomo **0**. El 0 significa “siempre verdadero, no hace falta mirar ningún átomo para saber si mostrarlo”. Por eso, si construyes una tabla número → símbolo solo con `output_atom`, los hechos quedarán sin nombre en sus reglas. `ctl.symbolic_atoms` sí conoce su número: `ctl.symbolic_atoms[Function("p", [Number(1)])].literal` es 3. Combinar las dos fuentes es lo que pide la tarea 3.

Algo parecido pasa con los átomos que oculta `#show`: no hay `output_atom` para ellos, pero `symbolic_atoms` los conoce.

### Reglas que gringo ya resolvió

Una regla cuyo cuerpo gringo puede evaluar completamente se convierte en un hecho o desaparece. `q(X) :- p(X), X > 1.` con `p(1..3)` llega como dos hechos, `q(2)` y `q(3)`, sin ninguna regla normal. Y `{q(X)} :- p(X).`, si `p` son hechos, llega como reglas de elección **sin cuerpo**, una por átomo.

### Los agregados se convierten en átomos auxiliares

```asp
1 { s(1); s(2) } 1.
```

no llega como una sentencia, sino como varias:

```text
#3.                                  ← auxiliar que es un hecho
{s(1); s(2)} :- #3.                  ← la elección
#8 :- 1 { s(1)=1; s(2)=1 }.          ← "al menos 1"
#9 :- 2 { s(1)=1; s(2)=1 }.          ← "al menos 2"
#10 :- #8, not #9.                   ← "entre 1 y 1"
:- #3, not #10.                      ← la cota es obligatoria
```

Es el mismo patrón que usaste a mano en el backend: un átomo auxiliar definido por una regla de peso y una restricción que lo exige. Los átomos `#3`, `#8`, `#9` y `#10` no tienen símbolo ni están en `symbolic_atoms`: son invención de gringo, y sus números pueden cambiar entre versiones.

### Términos mostrados

`#show k : q(1).` produce `output_term(k, [lit_q1])`: el término `k` se muestra cuando se cumple la condición. Para `#show 42.`, sin condición, gringo pasa una condición con un literal interno propio.

## Errores frecuentes

| síntoma | causa |
|---|---|
| el observador no recibe nada | lo registraste después de `ground` |
| los hechos aparecen como átomos sin nombre | `output_atom` les da el número 0. Usa `symbolic_atoms` |
| `end_step` no llega | todavía no has llamado a `solve` |
| dos `ground` seguidos cuentan como un paso | los pasos se cierran al resolver, no al instanciar |
| `solve` devuelve `UNKNOWN` sin modelos | registraste el observador con `replace=True` |
| los números de los auxiliares cambian entre versiones | son internos de gringo. No escribas tests que dependan de ellos |

## Para seguir

- Referencia de `clingo.backend.Observer` y `Control.register_observer`: <https://potassco.org/clingo/python-api/5.8/clingo/backend.html>
- Compara tu `ground_text` con `python -m clingo --text` sobre los mismos programas. `--text` usa una representación propia y no muestra los auxiliares igual, pero la estructura debería coincidir.
- Experimento: pasa por `count_rules` dos codificaciones equivalentes de un mismo problema y compara cuántas reglas genera cada una. Es la forma más directa de medir el coste de grounding de una decisión de modelado.
