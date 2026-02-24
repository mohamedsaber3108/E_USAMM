import axios from 'axios';

const client = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api/v1',
  timeout: 30000,
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Track if we're already refreshing to avoid infinite loops
let isRefreshing = false;

// Response interceptor for 401 handling
client.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    // Skip auth redirect for auth-check endpoints (user detail, refresh)
    const isAuthCheck = originalRequest?.url?.includes('/auth/user') ||
                        originalRequest?.url?.includes('/auth/token/refresh');

    if (error.response?.status === 401 && !isAuthCheck && !originalRequest._retry && !isRefreshing) {
      originalRequest._retry = true;
      isRefreshing = true;

      try {
        await axios.post(
          `${client.defaults.baseURL}/auth/token/refresh/`,
          {},
          { withCredentials: true }
        );
        isRefreshing = false;
        // Retry original request
        return client(originalRequest);
      } catch {
        isRefreshing = false;
        // Don't redirect — let the calling code handle it
      }
    }
    return Promise.reject(error);
  }
);

export default client;
