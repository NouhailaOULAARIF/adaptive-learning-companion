import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Le front est servi sur http://localhost:5173 en dev.
// Les appels vers /api sont redirigés (proxy) vers l'API FastAPI (port 8000),
// ce qui évite les soucis de CORS pendant le développement.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": "http://localhost:8000",
      "/health": "http://localhost:8000",
    },
  },
});
