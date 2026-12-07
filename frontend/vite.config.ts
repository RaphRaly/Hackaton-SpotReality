import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// Phones reach the laptop on the hotspot; Vite proxies both backends.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    host: "0.0.0.0",
    proxy: {
      "/dana": { target: "http://127.0.0.1:8001", rewrite: (p) => p.replace(/^\/dana/, "") },
      "/insurer": { target: "http://127.0.0.1:8002", rewrite: (p) => p.replace(/^\/insurer/, "") },
    },
  },
});
