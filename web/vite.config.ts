/// <reference types="vitest/config" />
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The front end is a static bundle that talks to the FastAPI service (PRD §9).
// In dev we proxy /api -> the local uvicorn server so the browser makes
// same-origin requests and CORS/cookies behave like production.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: process.env.NOVA_API_URL ?? "http://127.0.0.1:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
  test: {
    environment: "jsdom",
    globals: true,
    setupFiles: ["./src/test/setup.ts"],
    css: true,
    // Vitest owns src/*; Playwright owns e2e/* (run via `npm run test:e2e`).
    include: ["src/**/*.{test,spec}.{ts,tsx}"],
  },
});
