import { createRoot } from "react-dom/client";
import App from "./App.tsx";
import { logger } from "./lib/logger";
import "./i18n";
import "./index.css";
import "./styles/mobile.css";
import { applyTypeScaleFlag } from "./lib/typeScaleFlag";

applyTypeScaleFlag(import.meta.env.VITE_WT_TYPE_SCALE);

// Register Service Worker for PWA
if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js')
      .then((registration) => {
        logger.log('SW registered:', registration.scope);
        
        // Check for updates
        registration.addEventListener('updatefound', () => {
          const newWorker = registration.installing;
          if (newWorker) {
            newWorker.addEventListener('statechange', () => {
              if (newWorker.state === 'installed' && navigator.serviceWorker.controller) {
                // New content available, notify user
                logger.log('New content available, please refresh.');
              }
            });
          }
        });
      })
      .catch((error) => {
        logger.log('SW registration failed:', error);
      });
  });
}

createRoot(document.getElementById("root")!).render(<App />);
