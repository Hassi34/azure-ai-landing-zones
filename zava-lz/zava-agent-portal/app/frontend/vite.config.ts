// Vite build and Vitest configuration (portal ADR-0113). `npm run dev` proxies /api to a backend on
// localhost:8000, the same path Static Web Apps proxies to the linked Container App in Azure.
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  build: {
    outDir: "dist",
    sourcemap: false,
    // MSAL Browser is most of the bundle (~150 kB gzipped); one chunk is fine for this app.
    chunkSizeWarningLimit: 600,
  },
  server: {
    port: 5173,
    proxy: { "/api": "http://localhost:8000" },
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/test/setup.ts"],
    restoreMocks: true,
  },
});
