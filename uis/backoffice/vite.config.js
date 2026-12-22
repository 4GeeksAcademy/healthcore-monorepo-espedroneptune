import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { fileURLToPath } from "node:url";

const workspaceRoot = fileURLToPath(new URL("../../", import.meta.url));
const backendTarget = process.env.BACKEND_URL || "http://localhost:8000";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    fs: { allow: [workspaceRoot] },
    proxy: {
      "/api": {
        target: backendTarget,
        changeOrigin: true,
      },
      "/auth": {
        target: backendTarget,
        changeOrigin: true,
      },
      "/users": {
        target: backendTarget,
        changeOrigin: true,
      },
      "/profiles": {
        target: backendTarget,
        changeOrigin: true,
      },
      "/inventory": {
        target: backendTarget,
        changeOrigin: true,
      },
    },
  },
});
