/**
 * Lightweight logger that is silent in production builds.
 *
 * Use this instead of raw console.* for diagnostic output. `error` is kept in
 * production too (real failures should still surface in error trackers), while
 * `log`/`warn`/`info`/`debug` are stripped from production bundles.
 */
const isDev = import.meta.env.DEV;

export const logger = {
  log: (...args: unknown[]) => {
    if (isDev) console.log(...args);
  },
  info: (...args: unknown[]) => {
    if (isDev) console.info(...args);
  },
  warn: (...args: unknown[]) => {
    if (isDev) console.warn(...args);
  },
  debug: (...args: unknown[]) => {
    if (isDev) console.debug(...args);
  },
  // Errors always log — they should reach the browser console / error tracker.
  error: (...args: unknown[]) => {
    console.error(...args);
  },
};

export default logger;
