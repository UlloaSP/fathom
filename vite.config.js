import { readFileSync } from "node:fs";
import { defineConfig } from "vite";

/* El servidor de Python escribe .fathom-token al arrancar: su puerto y el token
 * que exige la API. En desarrollo, Vite lo mete en la página igual que hace el
 * propio servidor en producción, y le reenvía las llamadas a /api. */
function readFathomServer() {
  try {
    return JSON.parse(readFileSync(".fathom-token", "utf8"));
  } catch {
    return null;
  }
}

const fathomServer = readFathomServer();

export default defineConfig({
  plugins: [
    {
      name: "fathom-server-config",
      apply: "serve",
      transformIndexHtml(html) {
        const s = readFathomServer(); // se relee: el token cambia si reinicias el servidor
        if (!s) return html;
        const cfg = JSON.stringify({ token: s.token, timeout: s.timeout });
        return html.replace('id="fathom-server">null<', `id="fathom-server">${cfg}<`);
      },
    },
  ],
  server: {
    host: "127.0.0.1",
    port: 5173,
    proxy: {
      "/api": { target: `http://127.0.0.1:${fathomServer?.port ?? 4818}`, changeOrigin: true },
    },
  },
  build: {
    target: "es2022",
  },
});
