import axios from 'axios';
import { QueryCache, type QueryClientConfig } from '@tanstack/react-query';
import { toast } from 'sonner';
import i18n from '@/i18n';

/**
 * WT-16 switch. The server flag WT_QUERY_RETRY_ENABLED has no public read path before sign-in,
 * so the real switch is the build variable VITE_WT_QUERY_RETRY (same pattern as WT-15).
 * Unset or any other value: the QueryClient keeps today's options exactly.
 */
export function queryRetryEnabled(): boolean {
  return import.meta.env.VITE_WT_QUERY_RETRY === 'true';
}

/** Retries after the first failure (3 calls in all). Same count as today's `retry: 2`. */
export const MAX_RETRIES = 2;
const BASE_DELAY_MS = 1000;
const MAX_DELAY_MS = 8000;
/** A server asking for a longer wait than this is not waited for; the toast shows instead. */
const MAX_RETRY_AFTER_MS = 30_000;

type Kind = 'network' | 'timeout' | 'rate' | 'server' | 'client' | 'other';

function kindOf(error: unknown): Kind {
  if (!axios.isAxiosError(error)) return 'other';
  const status = error.response?.status;
  if (status === undefined) return error.code === 'ERR_CANCELED' ? 'other' : 'network';
  if (status === 408) return 'timeout';
  if (status === 429) return 'rate';
  if (status >= 500) return 'server';
  if (status >= 400) return 'client';
  return 'other';
}

/** Retry-After in milliseconds (seconds or HTTP date), or undefined. */
export function retryAfterMs(error: unknown, now: number = Date.now()): number | undefined {
  if (!axios.isAxiosError(error)) return undefined;
  const raw = error.response?.headers?.['retry-after'];
  if (raw === undefined || raw === null || raw === '') return undefined;
  const text = String(raw).trim();
  if (/^\d+$/.test(text)) return Number(text) * 1000;
  const at = Date.parse(text);
  return Number.isNaN(at) ? undefined : Math.max(0, at - now);
}

/**
 * Query retry decision. 4xx never retries, except 408 and 429. Network errors and 5xx retry.
 * 401 is a 4xx: the response interceptor in api/client.ts already refreshes once; this never adds a loop.
 * A Retry-After longer than 30 s is not waited for.
 */
export function shouldRetry(failureCount: number, error: unknown): boolean {
  if (failureCount >= MAX_RETRIES) return false;
  const kind = kindOf(error);
  if (kind === 'client' || kind === 'other') return false;
  if (kind === 'rate' || kind === 'timeout') {
    const wait = retryAfterMs(error);
    if (wait !== undefined && wait > MAX_RETRY_AFTER_MS) return false;
  }
  return true;
}

/** Delay before retry number `failureCount` (0-based): Retry-After if sent, else 1 s, 2 s, 4 s (cap 8 s). */
export function retryDelay(failureCount: number, error: unknown): number {
  const wait = retryAfterMs(error);
  if (wait !== undefined) return Math.min(wait, MAX_RETRY_AFTER_MS);
  return Math.min(BASE_DELAY_MS * 2 ** failureCount, MAX_DELAY_MS);
}

const MESSAGE_KEY: Partial<Record<Kind, string>> = {
  network: 'wt16.network',
  timeout: 'wt16.timeout',
  rate: 'wt16.rate',
  server: 'wt16.server',
};

// Query hashes that already showed a toast. Cleared when that query succeeds.
const toasted = new Set<string>();

/**
 * One friendly toast per failing query key. Only network errors, 408, 429 and 5xx toast:
 * 401 goes to the sign-in flow, and other 4xx are shown by the page itself.
 * Returns true when a toast was shown.
 */
export function notifyQueryError(error: unknown, queryHash: string): boolean {
  const key = MESSAGE_KEY[kindOf(error)];
  if (!key || toasted.has(queryHash)) return false;
  toasted.add(queryHash);
  toast.error(i18n.t(key), { id: `wt16:${queryHash}` });
  return true;
}

export function clearQueryToast(queryHash: string): void {
  toasted.delete(queryHash);
}

export function resetNetworkToasts(): void {
  toasted.clear();
}

/** Today's options, exactly. Used when the build variable is unset. */
const TODAY: QueryClientConfig = {
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000,
      retry: 2,
    },
  },
};

/**
 * QueryClient options for App.tsx. Off: identical to the old inline block.
 * On: smart retry and delay, one toast per failing key, and no retry on mutations
 * (a mutation that is safe to repeat sets its own `retry`, for example with shouldRetry).
 */
export function createQueryClientConfig(enabled: boolean = queryRetryEnabled()): QueryClientConfig {
  if (!enabled) return TODAY;
  return {
    queryCache: new QueryCache({
      onError: (error, query) => {
        notifyQueryError(error, query.queryHash);
      },
      onSuccess: (_data, query) => {
        clearQueryToast(query.queryHash);
      },
    }),
    defaultOptions: {
      queries: {
        staleTime: 5 * 60 * 1000,
        retry: shouldRetry,
        retryDelay,
      },
      mutations: { retry: false },
    },
  };
}
