# fathom

Ejercicios al estilo de Exercism para aprender un tema a fondo, organizados en tracks. Cada ejercicio trae una explicación larga de cómo funciona por dentro lo que practica, una plantilla con las firmas ya escritas, pistas por tarea, tests y una solución de referencia que se desbloquea al pasarlos. Se trabaja desde la web, con un editor integrado que ejecuta los tests en tu máquina, o desde la terminal.

## Tracks

| Track | Qué cubre | Ejercicios |
| --- | --- | --- |
| [`clingo`](tracks/clingo) | La API de Python de [clingo](https://potassco.org/clingo/) 5.8, del primer `Control` a tus propios propagadores y aplicaciones. Unas 47 000 palabras de explicación. | 29 en 11 niveles, 546 tests |

## Requisitos

- Python 3.10 o posterior, con `pip install -r requirements.txt` (clingo, pytest, markdown, pygments).
- Node.js 20.19 o posterior, para la web (Vite).

## Puesta en marcha

```text
pip install -r requirements.txt
npm install
npm start
```

`npm start` compila la web y la abre en `http://127.0.0.1:4818/`. La portada lista tus tracks; cada track tiene su mapa de niveles, su progreso y su índice de conceptos. En cada ejercicio, **Resolver en el editor** abre el espacio de trabajo: el enunciado a la izquierda, el editor a la derecha y, debajo, los resultados de los tests agrupados por tarea, con el código de cada test y el motivo exacto de cada fallo.

- `Ctrl` + `Enter` ejecuta los tests y `Ctrl` + `S` guarda. Además, se guarda solo mientras escribes.
- Lo que escribes va directamente a `tracks/<track>/exercises/<ejercicio>/<modulo>.py`, así que puedes alternar entre la web y tu editor de siempre.
- Al pasar todos los tests, el ejercicio queda completado, se desbloquea la solución de referencia y se actualiza tu progreso. El progreso lo calcula clingo: la portada de cada track enseña el programa lógico y su answer set.
- Los tests se cortan a los 90 segundos, por si tu código entra en un bucle.

Si tu intérprete de Python no se llama `python` (en macOS y Linux suele ser `python3`, y los scripts ya lo tienen en cuenta), indícalo con `PYTHON=/ruta/a/python npm start`.

## Desde la terminal

Todo funciona también sin navegador. Donde se pide un ejercicio vale `track/ejercicio` o solo `ejercicio`, si su nombre no se repite en otro track.

```text
python fathom.py                       # tus tracks (o el mapa, si solo hay uno)
python fathom.py map clingo            # el mapa de un track y tu progreso
python fathom.py next                  # qué ejercicio toca
python fathom.py test clingo/externals # tests agrupados por tarea
python fathom.py hint <ejercicio>
python fathom.py solution <ejercicio>
python fathom.py reset <ejercicio>     # vuelve a la plantilla; tu versión queda en un .bak
```

Restablecer una plantilla no borra tu progreso. El progreso de todos los tracks está en `.progress.json`; para empezar de cero, bórralo.

## Añadir un track

Un track es una carpeta dentro de `tracks/`:

```text
tracks/<track>/
  track.json                  nombre, textos de la portada y niveles con el orden de los ejercicios
  exercises/<ejercicio>/
    <modulo>.py               tu solución (empieza como plantilla)
    <modulo>_test.py          los tests (pytest, con @pytest.mark.task(taskno=N))
    .docs/introduction.md     el deep dive
    .docs/instructions.md     las tareas, como "## N. Título"
    .docs/hints.md            pistas por tarea
    .meta/config.json         título, dificultad, requisitos y conceptos
    .meta/exemplar.py         solución de referencia
    .meta/stub.py             copia intacta de la plantilla, para reset
```

[`tracks/clingo/track.json`](tracks/clingo/track.json) sirve de ejemplo de todos los campos. Los obligatorios son `name`, `subtitle` y `levels`; el resto (`order`, `headline`, `lead`, `targets`, `conceptsLabel`, `solutionNote`, `index`) solo ajusta los textos de la web. De momento el único ejecutor de tests es pytest (`"runner": "pytest"`), así que los ejercicios se escriben en Python.

Reinicia el servidor y el track aparece en la portada. `npm run verify` comprueba, en todos los tracks, que cada plantilla falla los tests, que cada solución de referencia los pasa y que no falta ningún documento; `python fathom.py verify <track>` lo hace solo para uno.

## Cómo está hecho

```text
index.html, src/              la web (Vite, JavaScript sin framework)
  src/app.js                  lista de tracks, mapas, ejercicios, índices y editor
  src/codemirror.js           el editor (CodeMirror 5), en un trozo aparte que se carga al abrirlo
server.py                     servidor local: API de la web y ejecutor de pytest
catalog.py                    renderiza los tracks y calcula el progreso con clingo
fathom.py                     la herramienta de línea de comandos
conftest.py                   resumen por tareas e informe JSON de pytest para la web
tracks/                       un track por carpeta
```

El servidor ejecuta código, así que solo escucha en `127.0.0.1`, comprueba la cabecera `Host` (contra DNS rebinding) y exige en cada llamada a la API un token aleatorio que solo conoce la página que sirve. Ninguna otra web abierta en tu navegador puede usarlo.

## Desarrollo

```text
npm run dev        # servidor de Python en modo API + Vite con recarga en caliente
npm run build      # compila la web en dist/
npm run verify     # comprueba todos los ejercicios de todos los tracks
```

`npm run dev` arranca los dos procesos: el servidor de Python escribe `.fathom-token` con su puerto y su token, y Vite lo usa para reenviar `/api` y meter el token en la página.

Tras cambiar de versión de clingo, ejecuta `npm run verify`: la API de bajo nivel (AST, propagadores, backend) cambia entre versiones y las explicaciones del track de clingo describen la 5.8.
