/* npm run dev: arranca a la vez el servidor de Python (API y tests) y Vite.
 *
 * Python escribe .fathom-token al arrancar; Vite lo necesita para saber a qué
 * puerto reenviar /api y qué token meter en la página, así que esperamos a
 * que exista antes de levantar Vite. */
import { spawn } from "node:child_process";
import { existsSync, rmSync } from "node:fs";
import { setTimeout as sleep } from "node:timers/promises";
import { createServer } from "vite";

const python = process.env.PYTHON || (process.platform === "win32" ? "python" : "python3");
rmSync(".fathom-token", { force: true }); // uno viejo apuntaría a un puerto muerto

const api = spawn(python, ["fathom.py", "serve", "--dev", "--no-browser"], { stdio: "inherit" });
api.on("error", err => {
  console.error(`\n  No se pudo arrancar Python (${python}): ${err.message}`);
  console.error("  Si tu intérprete se llama de otra forma: PYTHON=python3 npm run dev\n");
  process.exit(1);
});
api.on("exit", code => process.exit(code ?? 1));

for (let i = 0; !existsSync(".fathom-token"); i++) {
  if (i > 300) {
    console.error("  El servidor de Python no arrancó en 30 segundos.");
    api.kill();
    process.exit(1);
  }
  await sleep(100);
}

const vite = await createServer({ server: { open: true } });
await vite.listen();
vite.printUrls();

const stop = async () => {
  api.kill();
  await vite.close();
  process.exit(0);
};
process.on("SIGINT", stop);
process.on("SIGTERM", stop);
