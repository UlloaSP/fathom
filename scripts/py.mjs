/* Ejecuta `fathom.py <argumentos>` con el Python de tu sistema.
 * En Windows se llama `python`; en macOS y Linux, normalmente `python3`.
 * Para forzar otro: PYTHON=/ruta/a/python npm start */
import { spawn } from "node:child_process";

const python = process.env.PYTHON || (process.platform === "win32" ? "python" : "python3");
const child = spawn(python, ["fathom.py", ...process.argv.slice(2)], { stdio: "inherit" });
child.on("error", err => {
  console.error(`\n  No se pudo ejecutar Python (${python}): ${err.message}`);
  console.error("  Indica tu intérprete con la variable PYTHON, por ejemplo: PYTHON=python3 npm start\n");
  process.exit(1);
});
child.on("exit", code => process.exit(code ?? 1));
for (const sig of ["SIGINT", "SIGTERM"]) process.on(sig, () => child.kill(sig));
