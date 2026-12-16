import { describe, it, expect, vi, beforeEach } from 'vitest';
import { AxiosError, AxiosHeaders } from 'axios';

const toastError = vi.hoisted(() => vi.fn());
vi.mock('sonner', () => ({ toast: { error: toastError } }));
vi.mock('@/i18n', () => ({ default: { t: (k: string) => `T:${k}` } }));

import {
  shouldRetry,
  retryDelay,
  retryAfterMs,
  notifyQueryError,
  clearQueryToast,
  resetNetworkToasts,
  createQueryClientConfig,
  MAX_RETRIES,
} from './networkToast';

function httpError(status: number, headers: Record<string, string> = {}): AxiosError {
  const config = { headers: new AxiosHeaders() };
  return new AxiosError('x', 'ERR_BAD_RESPONSE', config, {}, {
    status,
    statusText: '',
    data: {},
    headers,
    config,
  });
}

function networkError(): AxiosError {
  return new AxiosError('Network Error', 'ERR_NETWORK');
}

beforeEach(() => {
  toastError.mockClear();
  resetNetworkToasts();
});

describe('retry decision table', () => {
  const rows: Array<[string, unknown, boolean]> = [
    ['network error', networkError(), true],
    ['500', httpError(500), true],
    ['502', httpError(502), true],
    ['503', httpError(503), true],
    ['408', httpError(408), true],
    ['429', httpError(429), true],
    ['400', httpError(400), false],
    ['401', httpError(401), false],
    ['403', httpError(403), false],
    ['404', httpError(404), false],
    ['422', httpError(422), false],
    ['cancelled', new AxiosError('c', 'ERR_CANCELED'), false],
    ['plain Error', new Error('boom'), false],
  ];
  it.each(rows)('first failure, %s -> %s', (_name, err, expected) => {
    expect(shouldRetry(0, err)).toBe(expected);
  });

  it('stops after the retry limit', () => {
    expect(shouldRetry(MAX_RETRIES - 1, httpError(500))).toBe(true);
    expect(shouldRetry(MAX_RETRIES, httpError(500))).toBe(false);
    expect(shouldRetry(MAX_RETRIES, networkError())).toBe(false);
  });

  it('does not wait for a Retry-After above 30 s', () => {
    expect(shouldRetry(0, httpError(429, { 'retry-after': '120' }))).toBe(false);
    expect(shouldRetry(0, httpError(429, { 'retry-after': '5' }))).toBe(true);
  });
});

describe('retry delay', () => {
  it('backs off 1 s, 2 s, 4 s and caps at 8 s', () => {
    const e = httpError(500);
    expect([0, 1, 2, 3, 4].map((n) => retryDelay(n, e))).toEqual([1000, 2000, 4000, 8000, 8000]);
  });
  it('uses Retry-After seconds, capped at 30 s', () => {
    expect(retryDelay(0, httpError(429, { 'retry-after': '7' }))).toBe(7000);
    expect(retryDelay(0, httpError(503, { 'retry-after': '999' }))).toBe(30000);
  });
  it('reads a Retry-After date', () => {
    const now = Date.parse('2026-12-16T10:00:00Z');
    const e = httpError(429, { 'retry-after': 'Wed, 16 Dec 2026 10:00:10 GMT' });
    expect(retryAfterMs(e, now)).toBe(10000);
    expect(retryAfterMs(httpError(429, { 'retry-after': 'soon' }))).toBeUndefined();
  });
});

describe('toast dedupe', () => {
  it('shows one toast per query key, then again after that key succeeds', () => {
    expect(notifyQueryError(httpError(500), 'k1')).toBe(true);
    expect(notifyQueryError(httpError(500), 'k1')).toBe(false);
    expect(notifyQueryError(networkError(), 'k1')).toBe(false);
    expect(toastError).toHaveBeenCalledTimes(1);
    expect(notifyQueryError(httpError(500), 'k2')).toBe(true);
    expect(toastError).toHaveBeenCalledTimes(2);
    clearQueryToast('k1');
    expect(notifyQueryError(httpError(500), 'k1')).toBe(true);
    expect(toastError).toHaveBeenCalledTimes(3);
  });

  it('picks the message by error kind and passes a stable id', () => {
    notifyQueryError(networkError(), 'a');
    notifyQueryError(httpError(429), 'b');
    notifyQueryError(httpError(408), 'c');
    notifyQueryError(httpError(503), 'd');
    expect(toastError.mock.calls.map((c) => c[0])).toEqual([
      'T:wt16.network',
      'T:wt16.rate',
      'T:wt16.timeout',
      'T:wt16.server',
    ]);
    expect(toastError.mock.calls[0][1]).toEqual({ id: 'wt16:a' });
  });

  it('shows no toast for 404 or other 4xx', () => {
    expect(notifyQueryError(httpError(404), 'n')).toBe(false);
    expect(notifyQueryError(httpError(422), 'n2')).toBe(false);
    expect(toastError).not.toHaveBeenCalled();
  });
});

describe('401 path', () => {
  it('never retries and never toasts, so the existing refresh and sign-in flow owns it', () => {
    const e = httpError(401);
    for (let n = 0; n < 5; n++) expect(shouldRetry(n, e)).toBe(false);
    expect(notifyQueryError(e, 'auth')).toBe(false);
    expect(toastError).not.toHaveBeenCalled();
  });
});

describe('build variable', () => {
  it('unset (off) gives exactly the old options', () => {
    expect(createQueryClientConfig(false)).toEqual({
      defaultOptions: { queries: { staleTime: 5 * 60 * 1000, retry: 2 } },
    });
  });
  it('default reader is off when the variable is not "true"', () => {
    expect(createQueryClientConfig()).toEqual(createQueryClientConfig(false));
  });
  it('on: smart retry, mutations do not retry, a query cache is set', () => {
    const cfg = createQueryClientConfig(true);
    expect(cfg.defaultOptions?.queries?.retry).toBe(shouldRetry);
    expect(cfg.defaultOptions?.queries?.retryDelay).toBe(retryDelay);
    expect(cfg.defaultOptions?.mutations?.retry).toBe(false);
    expect(cfg.queryCache).toBeDefined();
  });
});
