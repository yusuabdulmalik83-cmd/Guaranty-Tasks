import { fileURLToPath, URL } from "node:url";

import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig(({ mode }) => ({
  plugins: [react()],
  resolve: {
    alias: {
      "@": fileURLToPath(new URL("./src", import.meta.url)),
    },
  },
  build: {
    outDir: mode === "admin" ? "dist-admin" : "dist",
    rollupOptions: {
      input: mode === "admin"
        ? { index: fileURLToPath(new URL("./admin.html", import.meta.url)) }
        : {
            main: fileURLToPath(new URL("./index.html", import.meta.url)),
            admin: fileURLToPath(new URL("./admin.html", import.meta.url)),
          },
    },
  },
  server: {
    port: 5173,
    host: true,
  },
}));
