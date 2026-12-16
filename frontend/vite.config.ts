import { defineConfig, type Plugin } from "vite";
import react from "@vitejs/plugin-react";
import fs from "fs";
import path from "path";
import { visualizer } from "rollup-plugin-visualizer";

// P27-08b: the H5P player files of h5p-standalone are served by the app itself at /h5p-player/lib/ (no CDN).
// The sealed player page in public/h5p-player/ loads them. Build copies them to dist; dev serves them from node_modules.
const H5P_DIST = path.resolve(__dirname, "node_modules/h5p-standalone/dist");
const H5P_URL = "/h5p-player/lib/";
const h5pPlayerAssets = (): Plugin => ({
  name: "h5p-player-assets",
  configureServer(server) {
    server.middlewares.use(H5P_URL, (req, res, next) => {
      const rel = decodeURIComponent((req.url || "").split("?")[0]).replace(/^\/+/, "");
      const file = path.resolve(H5P_DIST, rel);
      if (!file.startsWith(H5P_DIST + path.sep) || !fs.existsSync(file) || !fs.statSync(file).isFile()) return next();
      res.setHeader("Access-Control-Allow-Origin", "*");
      res.end(fs.readFileSync(file));
    });
  },
  closeBundle() {
    if (fs.existsSync(H5P_DIST)) fs.cpSync(H5P_DIST, path.resolve(__dirname, "dist", H5P_URL.slice(1)), { recursive: true });
  },
});

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => ({
  server: {
    host: "::",
    port: 8080,
  },
  plugins: [
    react(),
    h5pPlayerAssets(),
    // Bundle analyzer - generates stats.html after build
    visualizer({
      open: false, // Set to true to auto-open after build
      gzipSize: true,
      brotliSize: true,
      filename: 'dist/stats.html',
    }),
  ],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          'react-vendor': ['react', 'react-dom', 'react-router-dom'],
          'ui-vendor': ['@radix-ui/react-dialog', '@radix-ui/react-dropdown-menu', '@radix-ui/react-tooltip'],
          'query-vendor': ['@tanstack/react-query'],
          'motion-vendor': ['framer-motion'],
          'form-vendor': ['react-hook-form', 'zod'],
          'chart-vendor': ['recharts'],
          'dnd-vendor': ['@dnd-kit/core', '@dnd-kit/sortable', '@dnd-kit/utilities'],
          'confetti-vendor': ['react-confetti'],
        },
      },
    },
    chunkSizeWarningLimit: 1000,
  },
}));
