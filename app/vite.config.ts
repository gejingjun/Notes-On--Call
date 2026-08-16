import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Tauri 固定端口，避免每次dev改地址
export default defineConfig({
  plugins: [react()],
  clearScreen: false,
  server: {
    port: 1420,
    strictPort: true,
  },
  envPrefix: ["VITE_", "TAURI_"],
  build: {
    target: "chrome105",
    minify: "esbuild",
    sourcemap: false,
  },
});
