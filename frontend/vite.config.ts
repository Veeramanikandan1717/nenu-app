import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// In development the API runs on :8000; Vite forwards /api to it.
const apiTarget = process.env.API_URL ?? "http://127.0.0.1:8000";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: { "/api": apiTarget },
  },
  build: {
    rolldownOptions: {
      output: {
        // Keep the chart library in its own file so the app code stays small and caches separately.
        codeSplitting: { groups: [{ name: "charts", test: /node_modules[\\/](recharts|d3-|victory)/ }] },
      },
    },
  },
});
