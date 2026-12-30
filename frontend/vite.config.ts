import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// In dev, /api is proxied to the Spring Boot backend so the browser sees one origin (no CORS).
export default defineConfig({
  plugins: [react()],
  resolve: { alias: { "@": new URL("./src", import.meta.url).pathname } },
  server: { port: 3000, proxy: { "/api": "http://localhost:8080" } },
});
