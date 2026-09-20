import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "node:path";

const api = process.env.API_PROXY || "http://localhost:8000";

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: { "@": path.resolve(__dirname, "./src") },
  },
  server: {
    host: true,
    port: 5173,
    proxy: {
      "^/(health|graph|runs|scenarios|alerts|stills|clips|sequences|cameras|perception)": {
        target: api,
        changeOrigin: true,
      },
    },
  },
});
