import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Proxy /api/* requests to the FastAPI backend during development,
// so the frontend can call e.g. fetch("/api/chat") without worrying
// about CORS or hardcoding http://localhost:8000 everywhere.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
