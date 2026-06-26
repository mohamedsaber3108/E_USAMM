import { useState, useCallback, useRef, useEffect } from "react";

export interface AsyncState<T> {
  data: T | null;
  isLoading: boolean;
  error: Error | null;
  isError: boolean;
  isSuccess: boolean;
}

export interface UseAsyncOptions<T> {
  onSuccess?: (data: T) => void;
  onError?: (error: Error) => void;
  initialData?: T | null;
}

/**
 * Custom hook for managing async operations with loading and error states.
 * Useful for imperative async operations (form submissions, button clicks, etc.)
 * For data fetching, prefer useQuery from @tanstack/react-query.
 */
export function useAsync<T>(options: UseAsyncOptions<T> = {}) {
  const { onSuccess, onError, initialData = null } = options;
  const [state, setState] = useState<AsyncState<T>>({
    data: initialData,
    isLoading: false,
    error: null,
    isError: false,
    isSuccess: false,
  });

  // Track if the component is mounted to prevent state updates after unmount
  const mountedRef = useRef(true);
  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const execute = useCallback(
    async (asyncFn: () => Promise<T>) => {
      setState((prev) => ({
        ...prev,
        isLoading: true,
        error: null,
        isError: false,
      }));

      try {
        const data = await asyncFn();
        if (mountedRef.current) {
          setState({
            data,
            isLoading: false,
            error: null,
            isError: false,
            isSuccess: true,
          });
          onSuccess?.(data);
        }
        return { data, error: null };
      } catch (err) {
        const error = err instanceof Error ? err : new Error(String(err));
        if (mountedRef.current) {
          setState((prev) => ({
            ...prev,
            isLoading: false,
            error,
            isError: true,
            isSuccess: false,
          }));
          onError?.(error);
        }
        return { data: null, error };
      }
    },
    [onSuccess, onError],
  );

  const reset = useCallback(() => {
    setState({
      data: initialData,
      isLoading: false,
      error: null,
      isError: false,
      isSuccess: false,
    });
  }, [initialData]);

  return {
    ...state,
    execute,
    reset,
    // Convenience aliases
    loading: state.isLoading,
    pending: state.isLoading,
  };
}

/**
 * Hook for tracking multiple async operations with individual loading states.
 * Useful for pages with multiple API calls.
 */
export function useAsyncLoading(keys: string[] = []) {
  const [loadingStates, setLoadingStates] = useState<Record<string, boolean>>(
    () => keys.reduce((acc, key) => ({ ...acc, [key]: false }), {}),
  );

  const setLoading = useCallback((key: string, isLoading: boolean) => {
    setLoadingStates((prev) => ({ ...prev, [key]: isLoading }));
  }, []);

  const isLoading = useCallback(
    (key?: string) => {
      if (key) return loadingStates[key] ?? false;
      return Object.values(loadingStates).some(Boolean);
    },
    [loadingStates],
  );

  const withLoading = useCallback(
    async <T>(key: string, asyncFn: () => Promise<T>): Promise<T> => {
      setLoading(key, true);
      try {
        return await asyncFn();
      } finally {
        setLoading(key, false);
      }
    },
    [setLoading],
  );

  return { loadingStates, setLoading, isLoading, withLoading };
}

export default useAsync;
