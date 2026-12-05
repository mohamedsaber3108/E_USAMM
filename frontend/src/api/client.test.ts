import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import axios from 'axios';
import client, { refreshSession } from './client';

vi.mock('../i18n', () => ({ default: { language: 'en' } }));

describe('one refresh at a time (SEC-10 follow-up)', () => {
  const defaultAdapter = client.defaults.adapter;
  beforeEach(() => vi.restoreAllMocks());
  afterEach(() => {
    client.defaults.adapter = defaultAdapter;
    vi.unstubAllGlobals();
  });

  it('three calls while a refresh runs share one request', async () => {
    let resolve!: () => void;
    const post = vi.spyOn(axios, 'post').mockImplementation(() => new Promise((r) => { resolve = () => r({ data: {} }); }));
    const a = refreshSession();
    const b = refreshSession();
    const c = refreshSession();
    expect(post).toHaveBeenCalledTimes(1);
    resolve();
    await Promise.all([a, b, c]);
    post.mockResolvedValue({ data: {} });
    await refreshSession();
    expect(post).toHaveBeenCalledTimes(2);
  });

  it('uses a Web Lock when the browser has one', async () => {
    const request = vi.fn((_name: string, cb: () => Promise<unknown>) => cb());
    vi.stubGlobal('navigator', { locks: { request } });
    vi.spyOn(axios, 'post').mockResolvedValue({ data: {} });
    await refreshSession();
    expect(request).toHaveBeenCalledWith('usam-token-refresh', expect.any(Function));
    vi.unstubAllGlobals();
  });

  it('two 401s at once trigger one refresh and both requests are retried', async () => {
    const post = vi.spyOn(axios, 'post').mockResolvedValue({ data: {} });
    const seen: Record<string, number> = {};
    client.defaults.adapter = async (config) => {
      const url = String(config.url);
      seen[url] = (seen[url] ?? 0) + 1;
      if (seen[url] === 1) {
        const err = Object.assign(new Error('401'), { config, response: { status: 401, data: {}, headers: {}, config } });
        throw err;
      }
      return { data: { ok: url }, status: 200, statusText: 'OK', headers: {}, config };
    };
    const [r1, r2] = await Promise.all([client.get('/courses/'), client.get('/notifications/')]);
    expect(r1.data.ok).toBe('/courses/');
    expect(r2.data.ok).toBe('/notifications/');
    expect(post).toHaveBeenCalledTimes(1);
  });

  it('a failed refresh gives back the original 401', async () => {
    vi.spyOn(axios, 'post').mockRejectedValue(new Error('refresh refused'));
    client.defaults.adapter = async (config) => {
      throw Object.assign(new Error('401'), { config, response: { status: 401, data: {}, headers: {}, config } });
    };
    await expect(client.get('/me/')).rejects.toMatchObject({ response: { status: 401 } });
  });

  it('a lock API that throws falls back to a plain refresh', async () => {
    vi.stubGlobal('navigator', { locks: { request: () => { throw new DOMException('blocked', 'SecurityError'); } } });
    const post = vi.spyOn(axios, 'post').mockResolvedValue({ data: {} });
    await refreshSession();
    expect(post).toHaveBeenCalledTimes(1);
  });

  it('a lock API that rejects with a DOMException falls back too', async () => {
    vi.stubGlobal('navigator', { locks: { request: () => Promise.reject(new DOMException('no', 'SecurityError')) } });
    const post = vi.spyOn(axios, 'post').mockResolvedValue({ data: {} });
    await refreshSession();
    expect(post).toHaveBeenCalledTimes(1);
  });
});
