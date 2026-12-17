import { defineConfig, loadEnv, type Plugin } from "vite";
import react from "@vitejs/plugin-react";
import fs from "fs";
import path from "path";
import { visualizer } from "rollup-plugin-visualizer";
// @ts-expect-error plain .mjs helper without types (WT-08)
import { wtHtmlFlags } from "./scripts/wt-html-flags.mjs";

// P27-08b: the H5P player files of h5p-standalone are served by the app itself at /h5p-player/lib/ (no CDN).
// The sealed player page in public/h5p-player/ loads them. Build copies them to dist; dev serves them from node_modules.
const H5P_DIST = path.resolve(__dirname, "node_modules/h5p-standalone/dist");
const H5P_URL = "/h5p-player/lib/";
let building = false;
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
  // A build without the player library would ship a broken H5P page, so it stops here (non-zero exit), never skips.
  config(_c, { command }) {
    if (command !== "build") return;
    building = true;
    for (const f of ["main.bundle.js", "frame.bundle.js"]) {
      if (!fs.existsSync(path.join(H5P_DIST, f))) {
        throw new Error(
          `[h5p-player-assets] ${path.join(H5P_DIST, f)} not found. Run "npm ci" in frontend/ so h5p-standalone 3.8.2 is installed, then build again.`,
        );
      }
    }
  },
  closeBundle() {
    if (building) fs.cpSync(H5P_DIST, path.resolve(__dirname, "dist", H5P_URL.slice(1)), { recursive: true }); // throws if missing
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
    // WT-08: index.html share and install lines follow VITE_WT_SHARE_ASSETS (off by default)
    wtHtmlFlags(loadEnv(mode, __dirname, "VITE_")),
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
