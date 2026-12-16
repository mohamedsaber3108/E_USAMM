import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent, act } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import fs from 'node:fs';
import path from 'node:path';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import client from '@/api/client';
import H5PPlayer from './H5PPlayer';
import { CONTENT_URL_RE, playerSrc, safeHttpUrl } from './h5pApi';

let lang = 'en';
vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string, opts?: Record<string, string>) => {
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], lang === 'ar' ? ar : en);
      return typeof v === 'string' ? v.replace(/\{\{(\w+)\}\}/g, (_m, k: string) => opts?.[k] ?? '') : key;
    },
    i18n: { language: lang },
  }),
}));
vi.mock('@/api/client', () => ({ default: { get: vi.fn() } }));

const SHA = 'a'.repeat(64);
const URL_OK = `/h5p-content/${SHA}/12-1900000000-${'b'.repeat(64)}/`;
const signed = (over: Record<string, unknown> = {}) => ({
  data: {
    url: URL_OK,
    expires_at: 1900000000,
    attribution: { title: 'Quiz', author: 'Ann', source: 'https://example.org/q', licence: 'CC BY', licence_url: 'javascript:alert(1)' },
    ...over,
  },
});
const mount = () => {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={qc}><H5PPlayer courseSlug="c1" packageId={12} /></QueryClientProvider>);
};

beforeEach(() => {
  lang = 'en';
  vi.mocked(client.get).mockReset();
});

describe('H5PPlayer', () => {
  it('shows nothing when the server switch is off (404)', async () => {
    vi.mocked(client.get).mockRejectedValue({ response: { status: 404 } });
    const { container } = mount();
    await waitFor(() => expect(client.get).toHaveBeenCalled());
    await waitFor(() => expect(container.querySelector('[data-testid="h5p-loading"]')).toBeNull());
    expect(container.querySelector('[data-testid="h5p-player"]')).toBeNull();
    expect(container.querySelector('iframe')).toBeNull();
  });

  it('puts the signed address in a sealed frame: scripts only, no same-origin, no referrer', async () => {
    vi.mocked(client.get).mockResolvedValue(signed());
    mount();
    const frame = (await screen.findByTitle('Interactive activity: Quiz')) as HTMLIFrameElement;
    expect(client.get).toHaveBeenCalledWith('/courses/c1/h5p/12/url/');
    expect(frame.getAttribute('sandbox')).toBe('allow-scripts');
    expect(frame.getAttribute('referrerpolicy')).toBe('no-referrer');
    expect(frame.getAttribute('src')).toBe(`/h5p-player/?src=${encodeURIComponent(URL_OK)}`);
  });

  it('refuses an address outside the own /h5p-content/ path', async () => {
    vi.mocked(client.get).mockResolvedValue(signed({ url: 'https://evil.example/h5p-content/x/' }));
    const { container } = mount();
    expect(await screen.findByTestId('h5p-unavailable')).toBeTruthy();
    expect(container.querySelector('iframe')).toBeNull();
  });

  it('shows the plain fallback with no frame for a missing entitlement (402) and a missing enrolment (403)', async () => {
    vi.mocked(client.get).mockRejectedValue({ response: { status: 402, data: { code: 'entitlement_required' } } });
    const first = mount();
    expect((await screen.findByTestId('h5p-unavailable')).getAttribute('data-reason')).toBe('entitlement_required');
    expect(first.container.querySelector('iframe')).toBeNull();
    first.unmount();
    vi.mocked(client.get).mockRejectedValue({ response: { status: 403, data: { code: 'not_enrolled' } } });
    mount();
    expect((await screen.findByTestId('h5p-unavailable')).getAttribute('data-reason')).toBe('not_enrolled');
  });

  it('shows attribution, links only plain http(s), and reads Arabic text', async () => {
    lang = 'ar';
    vi.mocked(client.get).mockResolvedValue(signed());
    mount();
    const cap = await screen.findByTestId('h5p-attribution');
    expect(cap.textContent).toContain('Quiz');
    expect(cap.textContent).toContain('CC BY');
    const links = Array.from(cap.querySelectorAll('a')).map(a => a.getAttribute('href'));
    expect(links).toEqual(['https://example.org/q']); // the javascript: licence link is dropped
    expect(cap.textContent).toContain(ar.h5p.source);
  });

  it('takes height and errors only from its own frame', async () => {
    vi.mocked(client.get).mockResolvedValue(signed());
    mount();
    const frame = (await screen.findByTitle('Interactive activity: Quiz')) as HTMLIFrameElement;
    const msg = { source: 'usam-h5p-player', type: 'height', value: 700 };
    act(() => { window.dispatchEvent(new MessageEvent('message', { data: msg, source: window })); });
    expect(frame.style.height).toBe('480px'); // not from the frame: ignored
    act(() => { window.dispatchEvent(new MessageEvent('message', { data: msg, source: frame.contentWindow })); });
    await waitFor(() => expect(frame.style.height).toBe('700px'));
    act(() => {
      window.dispatchEvent(new MessageEvent('message', { data: { source: 'usam-h5p-player', type: 'error' }, source: frame.contentWindow }));
    });
    expect(await screen.findByTestId('h5p-frame-error')).toBeTruthy();
    fireEvent.focus(frame);
  });
});

describe('helpers', () => {
  it('content address check and link check', () => {
    expect(CONTENT_URL_RE.test(URL_OK)).toBe(true);
    expect(CONTENT_URL_RE.test(URL_OK + 'x')).toBe(false);
    expect(CONTENT_URL_RE.test(`//evil.example${URL_OK}`)).toBe(false);
    expect(playerSrc(URL_OK).startsWith('/h5p-player/?src=')).toBe(true);
    expect(safeHttpUrl('javascript:alert(1)')).toBeNull();
    expect(safeHttpUrl('https://example.org/a')).toBe('https://example.org/a');
  });

  it('EN and AR have the same h5p keys', () => {
    expect(Object.keys(ar.h5p).sort()).toEqual(Object.keys(en.h5p).sort());
  });
});

describe('files that make the sealed player work', () => {
  const root = path.resolve(__dirname, '../../../..');
  const read = (p: string) => fs.readFileSync(path.join(root, p), 'utf8');

  it('h5p-standalone is pinned to exactly 3.8.2 in package.json and the lock', () => {
    const pkg = JSON.parse(read('frontend/package.json'));
    expect(pkg.dependencies['h5p-standalone']).toBe('3.8.2');
    const lock = JSON.parse(read('frontend/package-lock.json'));
    expect(lock.packages['node_modules/h5p-standalone'].version).toBe('3.8.2');
    expect(lock.packages['node_modules/h5p-standalone'].resolved).toContain('registry.npmjs.org');
  });

  it('the player page loads its own scripts only and checks the content address', () => {
    const html = read('frontend/public/h5p-player/index.html');
    const scripts = Array.from(html.matchAll(/<script[^>]*src="([^"]+)"/g)).map(m => m[1]);
    expect(scripts).toEqual(['/h5p-player/lib/main.bundle.js', '/h5p-player/player.js']);
    expect(read('frontend/public/h5p-player/player.js')).toContain('/^\\/h5p-content\\/');
  });

  it('nginx serves /h5p-content/ and /h5p-player/ with frame-ancestors self, not the SPA fallback', () => {
    const conf = read('deploy/nginx-eusam.conf');
    for (const loc of ['location ^~ /h5p-content/', 'location ^~ /h5p-player/']) {
      const start = conf.indexOf(loc);
      expect(start).toBeGreaterThan(-1);
      const block = conf.slice(start, conf.indexOf('\n    }', start));
      expect(block).toContain('frame-ancestors \'self\'');
      expect(block).toContain('X-Frame-Options "SAMEORIGIN"');
      // One CORS header only: nginx adds it for the static player files, Django adds it for the content.
      expect(block.includes('Access-Control-Allow-Origin')).toBe(loc.includes('h5p-player'));
    }
  });
});
