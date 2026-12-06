import "./style.css";
import { startApp } from "./app.js";

/* El servidor de Python (fathom.py serve) mete en la página su configuración:
 * el token que exige la API y el límite de tiempo de los tests. Sin ella no
 * hay datos ni editor, así que explicamos cómo arrancarlo. */

function readServerConfig() {
  try {
    return JSON.parse(document.getElementById("fathom-server").textContent);
  } catch {
    return null;
  }
}

function renderOffline(detail) {
  document.body.classList.remove("ws-mode");
  document.getElementById("main").innerHTML = `
    <div class="noserver">
      <h1>Falta el servidor de fathom</h1>
      <p>Esta web enseña los ejercicios y ejecuta tus tests en tu máquina, así que necesita el servidor de Python. Desde la carpeta del proyecto:</p>
      <div class="cmd"><span>Desarrollo</span><code>npm run dev</code></div>
      <div class="cmd"><span>Uso normal</span><code>npm start</code></div>
      <p>Después, recarga esta página.${detail ? ` Detalle: ${String(detail).replace(/[<>&]/g, "")}` : ""}</p>
    </div>`;
}

async function boot() {
  const server = readServerConfig();
  if (!server) {
    renderOffline();
    return;
  }
  try {
    const res = await fetch("/api/tracks", { headers: { "X-Fathom-Token": server.token } });
    if (!res.ok) throw new Error(`El servidor respondió ${res.status}.`);
    const { tracks } = await res.json();
    startApp(tracks, server);
  } catch (err) {
    renderOffline(err.message);
  }
}

boot();
