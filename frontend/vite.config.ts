import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// In Docker, nginx does this same job. See nginx.conf.
const api = {
  target: process.env.API_URL ?? "http://localhost:8000",
  rewrite: (path: string) => path.replace(/^\/api/, ""),
};

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { port: 3000, proxy: { "/api": api } },
  preview: { port: 3000, proxy: { "/api": api } },
});
