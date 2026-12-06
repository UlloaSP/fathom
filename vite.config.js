import { readFileSync } from "node:fs";
import { defineConfig } from "vite";

/* El servidor de Python escribe .track-token al arrancar: su puerto y el token
 * que exige la API. En desarrollo, Vite lo mete en la página igual que hace el
 * propio servidor en producción, y le reenvía las llamadas a /api. */
function readTrackServer() {
  try {
    return JSON.parse(readFileSync(".track-token", "utf8"));
  } catch {
    return null;
  }
}

const trackServer = readTrackServer();

export default defineConfig({
  plugins: [
    {
      name: "track-server-config",
      apply: "serve",
      transformIndexHtml(html) {
        const s = readTrackServer(); // se relee: el token cambia si reinicias el servidor
        if (!s) return html;
        const cfg = JSON.stringify({ token: s.token, timeout: s.timeout });
        return html.replace('id="track-server">null<', `id="track-server">${cfg}<`);
      },
    },
  ],
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: {
      "/api": { target: `http://127.0.0.1:${trackServer?.port ?? 4818}`, changeOrigin: true },
    },
  },
  build: {
    target: "es2022",
  },
});
