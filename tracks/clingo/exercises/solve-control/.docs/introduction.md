# El SolveControl

Todo lo que has hecho con modelos hasta ahora ha sido mirarlos. Este ejercicio va un paso más allá: **cambiar la búsqueda mientras ocurre**. Cada `Model` lleva un atributo `context`, un objeto `SolveControl` que te permite añadir cláusulas al solver desde dentro de `on_model`. Con eso puedes decirle a clasp «a partir de ahora, no me enseñes nada que se parezca a esto».

Parece poca cosa, pero con esa sola operación se construyen la proyección, la enumeración de modelos mínimos y las consecuencias valientes y prudentes. Es, de hecho, como clasp implementa por dentro varias de sus propias opciones. Al final del ejercicio habrás reimplementado algunas a mano y sabrás cuándo merece la pena hacerlo.

## Qué es el SolveControl

```python
def on_model(model):
    ctl = model.context            # SolveControl
    ctl.symbolic_atoms             # tabla de átomos, como Control.symbolic_atoms
    ctl.add_clause([...])          # nueva cláusula para el resto de la búsqueda
    ctl.add_nogood([...])          # lo mismo, escrito como nogood
```

Solo tiene esas tres cosas. Como el propio `Model`, **solo es válido dentro del callback** o, con `yield_`, hasta que pidas el siguiente modelo. No guardes `model.context` para usarlo después.

## Cláusulas y nogoods

Una **cláusula** es una disyunción de literales: al menos uno debe ser verdadero. Un **nogood** es un conjunto de literales que no pueden ser verdaderos todos a la vez. Son la misma restricción vista desde lados opuestos:

```text
cláusula   a ∨ ¬b ∨ c          "a, o no b, o c"
nogood     { ¬a, b, ¬c }        "no puede ser que a sea falso, b verdadero y c falso"
```

`add_nogood` no es más que `add_clause` con los literales negados. Este es su código completo en la API:

```python
def add_nogood(self, literals):
    self.add_clause([self._invert(lit) for lit in literals])
```

Usa la forma que se lea mejor en cada caso. «Al menos uno de estos átomos nuevos» es una cláusula. «No puede volver a ocurrir esta combinación» es un nogood.

Los literales se escriben como en las suposiciones: `(Symbol, bool)` o enteros. Dentro del callback, los enteros se obtienen de `model.context.symbolic_atoms`.

### Qué pasa al añadir una cláusula

```text
on_model(M)  ──▶  add_clause(C)  ──▶  clasp sigue buscando
                                       └─ todos los modelos siguientes cumplen C
```

La cláusula entra en la base de datos del solver como cualquier cláusula aprendida, y desde ese momento clasp la respeta. Tres propiedades conviene tenerlas muy presentes:

1. **Solo vale para la llamada a `solve` actual.** En la siguiente desaparece. Si la quieres permanente, añádela al programa.
2. **No afecta a los modelos ya reportados.** Solo filtra los que vienen.
3. **Una cláusula vacía termina la búsqueda.** Nada puede satisfacer `[]`, así que no hay más modelos y el resultado es el que se tenga hasta ese momento.

### La trampa de los símbolos inexistentes

`add_clause` convierte los símbolos en literales con el mismo código que las suposiciones de `solve`:

```python
atom = atoms[lit[0]]
if atom is not None:
    slit = atom.literal
else:
    slit = -1
p_lits[i] = slit if lit[1] else -slit
```

Un símbolo que no existe se convierte en `±1`, y el literal `1` puede ser el de cualquier átomo del programa. Con `{a; b; c}.`, donde `a` tiene el literal `1`, la cláusula `[(fantasma, False)]` («fantasma es falso», que se cumple siempre) se convierte en `[1]`, es decir, «`a` es verdadero». A partir de ese momento solo salen modelos con `a`, sin ningún aviso.

Si construyes cláusulas a partir de datos externos, comprueba que cada símbolo existe, o trabaja directamente con los literales de `symbolic_atoms`, que es lo que harás en este ejercicio.

## Cómo enumera clasp

Para entender lo que haces al añadir cláusulas, conviene saber qué hace clasp por su cuenta al enumerar. Tiene dos estrategias, que eliges con `--enum-mode`:

| modo | cómo evita repetir un modelo |
|---|---|
| `bt` | retrocede sistemáticamente sobre las decisiones; no añade nada |
| `record` | añade una cláusula de bloqueo por cada modelo encontrado |
| `auto` | elige según el problema (por defecto) |

Una **cláusula de bloqueo** dice «no vuelvas a darme exactamente este modelo»: es la disyunción de los literales del modelo, todos negados. Las cláusulas que tú añades conviven con lo que haga clasp; no lo sustituyen.

## Proyección

A menudo los answer sets tienen átomos auxiliares que no interesan. Si en `{p(1..3)}. {q(1..30)}.` solo te importa `p`, hay 8 combinaciones relevantes, pero clingo enumera 2³³ modelos: cada combinación de `p` aparece repetida 2³⁰ veces. Enumerar y quitar duplicados después no termina nunca.

### A mano, con cláusulas

Cada vez que llega un modelo, añade una cláusula que obligue a cambiar **al menos un átomo de la proyección**:

```text
modelo: p(1)=V  p(2)=F  p(3)=V   (q da igual)
cláusula de bloqueo:  ¬p(1) ∨ p(2) ∨ ¬p(3)
```

Cada combinación de `p` sale una sola vez, sin importar cuántas extensiones de `q` tenga. El número de llamadas a `on_model` es el número de proyecciones distintas, no el de answer sets.

### Con clasp: `--project`

clasp ya sabe hacer esto, y mejor. Necesitas dos cosas: el argumento `--project` y decir sobre qué átomos proyectar. Lo segundo se hace de una de tres formas:

| forma | ejemplo |
|---|---|
| en el programa | `#project p/1.` |
| desde Python, tras el grounding | `ctl.add_project([símbolos o literales])` |
| con los átomos visibles | `--project=show` usa lo que muestra `#show` |

Sin el argumento `--project`, ni `#project` ni `add_project` tienen efecto: clingo enumera todos los modelos, con duplicados, y no avisa. `add_project` tiene dos compañeros, `remove_project` y `replace_project`, para cambiar el conjunto de proyección entre llamadas a `solve`.

La diferencia con tu versión a mano está en la memoria. Tu enumeración guarda una cláusula por proyección, y con millones de proyecciones eso pesa. La proyección de clasp usa una variante del retroceso sistemático que no necesita almacenar cláusulas de bloqueo.

## Modelos mínimos

Un modelo es **mínimo** respecto a un predicado si no existe otro modelo cuyos átomos de ese predicado sean un subconjunto estricto. El ejemplo clásico son los conjuntos de impacto: elegir elementos que toquen todos los conjuntos dados, sin elegir ninguno de más.

Con nogoods se puede podar mucho: cuando llega un modelo con los átomos `S`, añade el nogood «todos los de `S` verdaderos». Eso prohíbe cualquier modelo futuro que contenga `S`, es decir, todos los superconjuntos de `S`, que no pueden ser mínimos.

Pero eso no basta, porque clasp no encuentra los modelos de menor a mayor. Si primero llega `{a, b, d}` y después `{a, d}`, el primero ya está reportado y no es mínimo. Hace falta un filtrado final. El razonamiento que justifica que el resultado es correcto:

- **Ningún modelo mínimo se pierde.** Un nogood solo bloquea superconjuntos estrictos de modelos ya encontrados, o el propio modelo encontrado. Un modelo mínimo no es superconjunto estricto de ningún otro modelo.
- **Lo que no es mínimo se filtra.** Tras la búsqueda, descartas todo modelo que tenga un subconjunto estricto entre los encontrados.

clasp ofrece también una forma integrada de enumerar modelos mínimos sobre los átomos visibles, usando su heurística de dominio:

```text
--heuristic=Domain --dom-mod=5,16 --enum-mode=domRec
```

En `--dom-mod=5,16`, el `5` es el modificador `false` y el `16` selecciona los átomos `show`: el solver intenta siempre poner a falso los átomos visibles. `domRec` registra cada solución como un nogood sobre sus átomos de dominio verdaderos, exactamente lo que harás tú en la tarea 3, pero con la heurística garantizando que los subconjuntos se encuentran antes. El resultado son los modelos mínimos sobre lo que muestra `#show`, sin necesidad de filtrar.

## Consecuencias a mano

En `model-anatomy` usaste `--enum-mode=brave` y `cautious`. Con `add_clause` puedes reimplementarlos, y verás que la idea es sencilla.

**Valientes** (verdaderos en algún modelo). Lleva un conjunto de átomos ya vistos como verdaderos. Tras cada modelo, exige que el siguiente aporte al menos uno nuevo:

```text
vistos = { átomos verdaderos en algún modelo hasta ahora }
cláusula: ∨ { a : a no está en vistos }
```

Si no queda ningún átomo sin ver, has terminado. Si la búsqueda se agota, también: no hay modelos con átomos nuevos.

**Prudentes** (verdaderos en todos los modelos). Lleva un conjunto de candidatos, que empieza siendo el primer modelo. Tras cada modelo, quédate con la intersección y exige que el siguiente descarte al menos uno:

```text
candidatos = átomos verdaderos en todos los modelos hasta ahora
cláusula: ∨ { ¬a : a está en candidatos }
```

En los dos casos, cada modelo cambia al menos un átomo del conjunto, así que el número de modelos está acotado por el número de átomos, no por el número de answer sets, que puede ser exponencial. Un programa con `{ q(1..40) }.` tiene 2⁴⁰ answer sets, pero sus consecuencias valientes se calculan con unos pocos modelos.

## ¿A mano o con opciones de clasp?

| quieres | opción de clasp | a mano con `add_clause` |
|---|---|---|
| proyección | `--project` | cuando la proyección depende de algo que solo sabe Python |
| modelos mínimos | `--heuristic=Domain --dom-mod=5,16 --enum-mode=domRec` | cuando el orden no es la inclusión, o es una mezcla |
| consecuencias | `--enum-mode=brave/cautious` | cuando quieres consecuencias de algo que no es un átomo visible |
| restricciones dinámicas | no hay | cuando la restricción depende de una base de datos, una API o un cálculo externo |

La regla: si clasp tiene la opción, úsala, porque es más rápida y no acumula cláusulas. Usa `add_clause` cuando el criterio de lo que quieres excluir viva en tu código Python.

## Errores frecuentes

| síntoma | causa |
|---|---|
| la cláusula no afecta a la siguiente llamada a `solve` | las cláusulas del `SolveControl` solo duran un paso |
| los modelos se filtran de forma absurda | un símbolo inexistente se convirtió en el literal `±1` |
| `#project` no hace nada | falta el argumento `--project` |
| salen modelos no mínimos | clasp encontró un superconjunto antes que el subconjunto; falta el filtrado final |
| la proyección a mano no termina | la cláusula no incluye todos los átomos proyectados |
| el proceso muere | usaste `model.context` fuera del callback |
| la enumeración termina tras el primer modelo | añadiste una cláusula vacía |

## Para seguir

- Referencia de `SolveControl` y `Model.context`: <https://potassco.org/clingo/python-api/5.8/clingo/solving.html>
- Referencia de `Control.add_project`, `remove_project` y `replace_project`: <https://potassco.org/clingo/python-api/5.8/clingo/control.html>
- Gebser, Kaufmann y Schaub, *Solution Enumeration for Projected Boolean Search Problems* (CPAIOR 2009), sobre la proyección sin cláusulas de bloqueo.
- Experimento recomendado: cuenta cuántas veces se llama a `on_model` en `brave_by_hand` con el programa `{ q(1..40) }. r :- q(7), q(8).` y compáralo con el número de átomos.
