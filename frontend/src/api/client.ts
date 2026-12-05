import axios from 'axios';
import i18n from '../i18n';

const client = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api/v1',
  timeout: 30000,
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor: attach current language
client.interceptors.request.use((config) => {
  const lang = i18n.language?.startsWith('ar') ? 'ar' : 'en';
  config.params = { ...config.params, lang };
  return config;
});

// One refresh at a time. Inside a tab, every 401 waits for the same refresh. Across tabs, a
// Web Lock makes the second tab wait; its request then carries the rotated cookie the first tab
// received. Refresh tokens work once (BLACKLIST_AFTER_ROTATION), so two tabs must never send the
// same old token at the same time.
let refreshInFlight: Promise<void> | null = null;

export function refreshSession(): Promise<void> {
  if (!refreshInFlight) {
    const run = () =>
      axios
        .post(`${client.defaults.baseURL}/auth/token/refresh/`, {}, { withCredentials: true, timeout: 10000 })
        .then(() => undefined);
    const locks = typeof navigator !== 'undefined' ? navigator.locks : undefined;
    let job: Promise<void>;
    if (locks?.request) {
      // A lock API that throws or rejects (for example in a sandboxed frame) falls back to a plain refresh.
      try {
        job = Promise.resolve(locks.request('usam-token-refresh', run)).catch((err: unknown) =>
          err instanceof DOMException ? run() : Promise.reject(err),
        );
      } catch {
        job = run();
      }
    } else {
      job = run();
    }
    refreshInFlight = job.finally(() => {
      refreshInFlight = null;
    });
  }
  return refreshInFlight;
}

// Response interceptor for 401 handling
client.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    // Skip auth redirect for auth-check endpoints (user detail, refresh)
    const isAuthCheck = originalRequest?.url?.includes('/auth/user') ||
                        originalRequest?.url?.includes('/auth/token/refresh');

    if (error.response?.status === 401 && !isAuthCheck && originalRequest && !originalRequest._retry) {
      originalRequest._retry = true;
      try {
        await refreshSession();
        return client(originalRequest);
      } catch {
        // refresh failed: fall through with the original 401
      }
    }
    return Promise.reject(error);
  }
);

export default client;
