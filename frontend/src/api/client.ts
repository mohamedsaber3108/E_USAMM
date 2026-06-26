import axios, {
  AxiosError,
  AxiosRequestConfig,
  InternalAxiosRequestConfig,
} from "axios";

// Retry configuration
const RETRY_CONFIG = {
  maxRetries: 3,
  initialDelay: 1000, // 1 second
  maxDelay: 10000, // 10 seconds
  retryableStatusCodes: [408, 429, 500, 502, 503, 504],
};

// Extended config type to include retry metadata
interface RetryableRequestConfig extends InternalAxiosRequestConfig {
  _retryCount?: number;
  _retry?: boolean;
}

// Create axios instance
const client = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "/api/v1",
  timeout: 30000,
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
  },
});

// Track if we're already refreshing to avoid infinite loops
let isRefreshing = false;

/**
 * Calculate delay for exponential backoff
 * @param retryCount - Current retry attempt number
 * @returns Delay in milliseconds
 */
function calculateDelay(retryCount: number): number {
  const delay = Math.min(
    RETRY_CONFIG.initialDelay * Math.pow(2, retryCount),
    RETRY_CONFIG.maxDelay,
  );
  // Add jitter (random factor) to prevent thundering herd
  return delay * (0.5 + Math.random() * 0.5);
}

/**
 * Check if an error should trigger a retry
 * @param error - The axios error
 * @returns Whether the request should be retried
 */
function shouldRetry(error: AxiosError): boolean {
  // Don't retry if no response (network error) - we'll handle this separately
  if (!error.response) {
    // Retry on network errors (ECONNREFUSED, ETIMEDOUT, etc.)
    return true;
  }

  const status = error.response.status;

  // Don't retry 4xx errors (except 408 Request Timeout and 429 Too Many Requests)
  if (status >= 400 && status < 500) {
    return status === 408 || status === 429;
  }

  // Retry 5xx errors
  return RETRY_CONFIG.retryableStatusCodes.includes(status);
}

/**
 * Sleep for a given number of milliseconds
 */
function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * Emit a custom event for retry status updates
 */
function emitRetryEvent(
  config: RetryableRequestConfig,
  retryCount: number,
  maxRetries: number,
  delay: number,
) {
  if (typeof window !== "undefined") {
    window.dispatchEvent(
      new CustomEvent("api:retry", {
        detail: {
          url: config.url,
          retryCount,
          maxRetries,
          delay,
          message: `Retrying request (${retryCount}/${maxRetries})...`,
        },
      }),
    );
  }
}

// Request interceptor
client.interceptors.request.use(
  (config) => {
    // Initialize retry count using type assertion
    const retryConfig = config as RetryableRequestConfig;
    if (!retryConfig._retryCount) {
      retryConfig._retryCount = 0;
    }
    return config;
  },
  (error) => Promise.reject(error),
);

// Response interceptor for retry logic and 401 handling
client.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as RetryableRequestConfig;

    // If no config, reject immediately
    if (!originalRequest) {
      return Promise.reject(error);
    }

    // Initialize retry count if not set
    if (!originalRequest._retryCount) {
      originalRequest._retryCount = 0;
    }

    // Handle 401 Unauthorized (token refresh)
    const isAuthCheck =
      originalRequest?.url?.includes("/auth/user") ||
      originalRequest?.url?.includes("/auth/token/refresh");

    if (
      error.response?.status === 401 &&
      !isAuthCheck &&
      !originalRequest._retry &&
      !isRefreshing
    ) {
      originalRequest._retry = true;
      isRefreshing = true;

      try {
        await axios.post(
          `${client.defaults.baseURL}/auth/token/refresh/`,
          {},
          { withCredentials: true },
        );
        isRefreshing = false;
        // Retry original request
        return client(originalRequest);
      } catch {
        isRefreshing = false;
        // Don't redirect — let the calling code handle it
        return Promise.reject(error);
      }
    }

    // Check if we should retry
    if (
      shouldRetry(error) &&
      originalRequest._retryCount < RETRY_CONFIG.maxRetries
    ) {
      originalRequest._retryCount += 1;

      const delay = calculateDelay(originalRequest._retryCount);

      // Emit retry event for UI notification
      emitRetryEvent(
        originalRequest,
        originalRequest._retryCount,
        RETRY_CONFIG.maxRetries,
        delay,
      );

      // Wait before retrying
      await sleep(delay);

      // Retry the request
      return client(originalRequest);
    }

    // No more retries or non-retryable error
    return Promise.reject(error);
  },
);

export default client;

// Export retry configuration for external use
export const retryConfig = RETRY_CONFIG;

// Utility function to check if an error is retryable
export { shouldRetry };
