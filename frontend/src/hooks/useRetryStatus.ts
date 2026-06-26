import { useState, useEffect, useCallback } from "react";

export interface RetryStatus {
  isRetrying: boolean;
  retryCount: number;
  maxRetries: number;
  message: string;
  url: string | undefined;
}

interface RetryEventDetail {
  url: string;
  retryCount: number;
  maxRetries: number;
  delay: number;
  message: string;
}

/**
 * Hook to track API retry status and display to users
 *
 * @example
 * ```tsx
 * const { retryStatus, clearRetryStatus } = useRetryStatus();
 *
 * if (retryStatus.isRetrying) {
 *   return <div>{retryStatus.message}</div>;
 * }
 * ```
 */
export function useRetryStatus() {
  const [retryStatus, setRetryStatus] = useState<RetryStatus>({
    isRetrying: false,
    retryCount: 0,
    maxRetries: 3,
    message: "",
    url: undefined,
  });

  const handleRetryEvent = useCallback((event: Event) => {
    const customEvent = event as CustomEvent<RetryEventDetail>;
    const { retryCount, maxRetries, message, url } = customEvent.detail;

    setRetryStatus({
      isRetrying: true,
      retryCount,
      maxRetries,
      message,
      url,
    });
  }, []);

  const clearRetryStatus = useCallback(() => {
    setRetryStatus({
      isRetrying: false,
      retryCount: 0,
      maxRetries: 3,
      message: "",
      url: undefined,
    });
  }, []);

  useEffect(() => {
    // Listen for retry events
    window.addEventListener("api:retry", handleRetryEvent);

    return () => {
      window.removeEventListener("api:retry", handleRetryEvent);
    };
  }, [handleRetryEvent]);

  // Auto-clear retry status after a delay when not retrying
  useEffect(() => {
    if (!retryStatus.isRetrying && retryStatus.message) {
      const timer = setTimeout(clearRetryStatus, 3000);
      return () => clearTimeout(timer);
    }
  }, [retryStatus.isRetrying, retryStatus.message, clearRetryStatus]);

  return {
    retryStatus,
    clearRetryStatus,
  };
}

export default useRetryStatus;
