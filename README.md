# clingo-track

Ejercicios al estilo de Exercism para aprender a fondo la API de Python de [clingo](https://potassco.org/clingo/) 5.8: desde el primer `Control` hasta escribir tus propios propagadores y aplicaciones.

Son 29 ejercicios en 11 niveles y 546 tests. Cada ejercicio trae una explicación larga de cómo funciona por dentro la parte de la API que practica (unas 47 000 palabras en total), una plantilla con las firmas ya escritas, pistas por tarea y una solución de referencia que se desbloquea al pasar los tests. Todo se hace desde la web, con un editor integrado que ejecuta los tests con el clingo de tu máquina.

## Requisitos

- Python 3.10 o posterior, con `pip install -r requirements.txt` (clingo, pytest, markdown, pygments).
- Node.js 20.19 o posterior, para la web (Vite).

## Puesta en marcha

```text
pip install -r requirements.txt
npm install
npm start
```

`npm start` compila la web y abre el track en `http://127.0.0.1:4818/`. En cada ejercicio, **Resolver en el editor** abre el espacio de trabajo: el enunciado a la izquierda, el editor de Python a la derecha y, debajo, los resultados de los tests agrupados por tarea, con el código de cada test y el motivo exacto de cada fallo.

- `Ctrl` + `Enter` ejecuta los tests y `Ctrl` + `S` guarda. Además, se guarda solo mientras escribes.
- Lo que escribes va directamente a `exercises/<ejercicio>/<modulo>.py`, así que puedes alternar entre la web y tu editor de siempre.
- Al pasar todos los tests, el ejercicio queda completado, se desbloquea la solución de referencia y se actualiza tu progreso. El progreso lo calcula clingo: la portada enseña el programa lógico y su answer set.
- Los tests se cortan a los 90 segundos, por si tu código entra en un bucle.

Si tu intérprete de Python no se llama `python` (en macOS y Linux suele ser `python3`, y los scripts ya lo tienen en cuenta), indícalo con `PYTHON=/ruta/a/python npm start`.

## Desde la terminal

Todo funciona también sin navegador:

```text
python track.py                    # mapa del track y tu progreso
python track.py next               # qué ejercicio toca
python track.py test <ejercicio>   # tests agrupados por tarea
python track.py hint <ejercicio>
python track.py solution <ejercicio>
python track.py reset <ejercicio>  # vuelve a la plantilla; tu versión queda en un .bak
```

Restablecer una plantilla no borra tu progreso. Para empezar el track de cero, borra `.progress.json`.

## Cómo está hecho

```text
index.html, src/              la web (Vite, JavaScript sin framework)
  src/app.js                  mapa, ejercicios, índice de la API y editor
  src/codemirror.js           el editor (CodeMirror 5), en un trozo aparte que se carga al abrirlo
server.py                     servidor local: API de la web y ejecutor de pytest
track_data.py                 renderiza los ejercicios y calcula el progreso con clingo
track.py                      la herramienta de línea de comandos
conftest.py                   resumen por tareas e informe JSON de pytest para la web
config.json                   niveles y orden de los ejercicios
exercises/<ejercicio>/
  <modulo>.py                 tu solución (empieza como plantilla)
  <modulo>_test.py            los tests
  .docs/introduction.md       el deep dive
  .docs/instructions.md       las tareas
  .docs/hints.md              pistas por tarea
  .meta/config.json           título, requisitos, conceptos de la API
  .meta/exemplar.py           solución de referencia
  .meta/stub.py               copia intacta de la plantilla, para reset
```

El servidor ejecuta código, así que solo escucha en `127.0.0.1`, comprueba la cabecera `Host` (contra DNS rebinding) y exige en cada llamada a la API un token aleatorio que solo conoce la página que sirve. Ninguna otra web abierta en tu navegador puede usarlo.

## Desarrollo

```text
npm run dev        # servidor de Python en modo API + Vite con recarga en caliente
npm run build      # compila la web en dist/
npm run verify     # comprueba los 29 ejercicios
```

`npm run dev` arranca los dos procesos: el servidor de Python escribe `.track-token` con su puerto y su token, y Vite lo usa para reenviar `/api` y meter el token en la página.

`npm run verify` comprueba, para cada ejercicio, que la plantilla falla los tests, que la solución de referencia los pasa y que no falta ningún documento. Ejecútalo tras cambiar de versión de clingo: la API de bajo nivel (AST, propagadores, backend) cambia entre versiones y las explicaciones describen la 5.8.
