import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// Phones reach the laptop on the hotspot; Vite proxies both backends.
// Only /dana/api and /insurer/api go to the backends: /dana and /insurer are screens.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    host: "0.0.0.0",
    proxy: {
      "/dana/api": { target: "http://127.0.0.1:8001", rewrite: (p) => p.replace(/^\/dana/, "") },
      "/insurer/api": { target: "http://127.0.0.1:8002", rewrite: (p) => p.replace(/^\/insurer/, "") },
    },
  },
});
