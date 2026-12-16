import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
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
    const shrink = { source: 'usam-h5p-player', type: 'height', value: 300 };
    act(() => { window.dispatchEvent(new MessageEvent('message', { data: shrink, source: frame.contentWindow })); });
    await waitFor(() => expect(frame.style.height).toBe('300px')); // shrinks as well as grows
  });

  const fromFrame = (f: HTMLIFrameElement, type: string) =>
    act(() => {
      window.dispatchEvent(new MessageEvent('message', { data: { source: 'usam-h5p-player', type }, source: f.contentWindow }));
    });

  it('on a frame error asks for a new signed link once, then shows Try again and Continue', async () => {
    vi.mocked(client.get).mockResolvedValue(signed());
    mount();
    const f1 = (await screen.findByTitle('Interactive activity: Quiz')) as HTMLIFrameElement;
    fromFrame(f1, 'error');
    await waitFor(() => expect(client.get).toHaveBeenCalledTimes(2)); // the one silent retry
    expect(screen.queryByTestId('h5p-frame-error')).toBeNull();
    await waitFor(() => expect(screen.getByTitle('Interactive activity: Quiz')).not.toBe(f1)); // a new frame
    const f2 = screen.getByTitle('Interactive activity: Quiz') as HTMLIFrameElement;
    fromFrame(f1, 'error'); // the old frame is no longer trusted
    expect(screen.queryByTestId('h5p-frame-error')).toBeNull();
    fromFrame(f2, 'error');
    expect(await screen.findByTestId('h5p-frame-error')).toBeTruthy();
    expect(client.get).toHaveBeenCalledTimes(2);
    expect(screen.getByTestId('h5p-retry')).toBeTruthy();
    expect(screen.getByTestId('h5p-continue')).toBeTruthy();
  });

  it('shows a loading note, then a timeout with Try again and a way to continue the lesson', async () => {
    vi.mocked(client.get).mockResolvedValue(signed());
    const onContinue = vi.fn();
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(<QueryClientProvider client={qc}><H5PPlayer courseSlug="c1" packageId={12} loadTimeoutMs={40} onContinue={onContinue} /></QueryClientProvider>);
    await screen.findByTitle('Interactive activity: Quiz');
    expect(screen.getByTestId('h5p-frame-loading')).toBeTruthy();
    expect(await screen.findByTestId('h5p-frame-timeout')).toBeTruthy();
    expect(screen.queryByTestId('h5p-frame-loading')).toBeNull();
    // Try again: new link, loading again, new timer
    fireEvent.click(screen.getByTestId('h5p-retry'));
    await waitFor(() => expect(client.get).toHaveBeenCalledTimes(2));
    expect(await screen.findByTestId('h5p-frame-timeout')).toBeTruthy();
    // Focus stays inside the player after the buttons act
    fireEvent.click(screen.getByTestId('h5p-retry'));
    expect(screen.getByTestId('h5p-shell').contains(document.activeElement)).toBe(true);
    // Continue the lesson
    fireEvent.click(await screen.findByTestId('h5p-continue'));
    expect(onContinue).toHaveBeenCalledTimes(1);
    expect(await screen.findByTestId('h5p-skipped')).toBeTruthy();
    expect(document.querySelector('iframe')).toBeNull();
    await waitFor(() => expect(document.activeElement).toBe(screen.getByTestId('h5p-shell')));
  });

  describe('with IntersectionObserver (lazy frame)', () => {
    let cb: ((e: Array<{ isIntersecting: boolean }>) => void) | null = null;
    beforeEach(() => {
      cb = null;
      class IO {
        constructor(fn: (e: Array<{ isIntersecting: boolean }>) => void) { cb = fn; }
        observe() {}
        disconnect() {}
        unobserve() {}
      }
      vi.stubGlobal('IntersectionObserver', IO);
    });
    afterEach(() => { vi.unstubAllGlobals(); });
    const mountFast = () => {
      const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
      return render(<QueryClientProvider client={qc}><H5PPlayer courseSlug="c1" packageId={12} loadTimeoutMs={40} /></QueryClientProvider>);
    };

    it('starts no timer while the frame is off-screen', async () => {
      vi.mocked(client.get).mockResolvedValue(signed());
      mountFast();
      await screen.findByTitle('Interactive activity: Quiz');
      await new Promise((r) => setTimeout(r, 150));
      expect(screen.queryByTestId('h5p-frame-timeout')).toBeNull();
      expect(screen.getByTestId('h5p-frame-loading')).toBeTruthy();
    });

    it('starts the timer when the frame comes near, and the timeout still shows Retry', async () => {
      vi.mocked(client.get).mockResolvedValue(signed());
      mountFast();
      await screen.findByTitle('Interactive activity: Quiz');
      await waitFor(() => expect(cb).not.toBeNull());
      act(() => cb!([{ isIntersecting: true }]));
      expect(await screen.findByTestId('h5p-frame-timeout')).toBeTruthy();
      expect(screen.getByTestId('h5p-retry')).toBeTruthy();
    });

    it('stops the timer when the frame leaves the screen before it fires', async () => {
      vi.mocked(client.get).mockResolvedValue(signed());
      mountFast();
      await screen.findByTitle('Interactive activity: Quiz');
      await waitFor(() => expect(cb).not.toBeNull());
      act(() => cb!([{ isIntersecting: true }]));
      act(() => cb!([{ isIntersecting: false }]));
      await new Promise((r) => setTimeout(r, 150));
      expect(screen.queryByTestId('h5p-frame-timeout')).toBeNull();
    });
  });

  it('keeps focus inside the player container when the frame takes it, and can leave it by keyboard', async () => {
    vi.mocked(client.get).mockResolvedValue(signed());
    mount();
    const frame = (await screen.findByTitle('Interactive activity: Quiz')) as HTMLIFrameElement;
    const shell = screen.getByTestId('h5p-shell');
    act(() => frame.focus());
    expect(shell.contains(document.activeElement)).toBe(true);
    fromFrame(frame, 'ready');
    // out of the frame: the attribution link is the next tab stop inside the container; Escape route is the page's own
    const link = screen.getByText(en.h5p.source) as HTMLAnchorElement;
    act(() => link.focus());
    expect(document.activeElement).toBe(link);
    expect(document.activeElement).not.toBe(frame);
  });

  it('sets lang and dir on the wrapper and reads Arabic text for Arabic', async () => {
    lang = 'ar';
    vi.mocked(client.get).mockRejectedValue({ response: { status: 403, data: { code: 'not_enrolled' } } });
    mount();
    const msg = await screen.findByTestId('h5p-unavailable');
    expect(msg.textContent).toBe(ar.h5p.notEnrolled);
    const shell = msg.parentElement as HTMLElement;
    expect(shell.getAttribute('dir')).toBe('rtl');
    expect(shell.getAttribute('lang')).toBe('ar');
  });

  it('keeps ltr and lang en for English', async () => {
    vi.mocked(client.get).mockResolvedValue(signed());
    mount();
    const shell = await screen.findByTestId('h5p-shell');
    expect(shell.getAttribute('dir')).toBe('ltr');
    expect(shell.getAttribute('lang')).toBe('en');
  });

  it('the paid-only message links to the plans page', async () => {
    vi.mocked(client.get).mockRejectedValue({ response: { status: 402, data: { code: 'entitlement_required' } } });
    mount();
    const link = (await screen.findByTestId('h5p-upgrade-link')) as HTMLAnchorElement;
    expect(link.getAttribute('href')).toBe('/pricing');
    expect(link.textContent).toBe(en.h5p.upgrade);
  });

  it('a generic server error does not show the upgrade link', async () => {
    vi.mocked(client.get).mockRejectedValue({ response: { status: 500 } });
    mount();
    await screen.findByTestId('h5p-unavailable');
    expect(screen.queryByTestId('h5p-upgrade-link')).toBeNull();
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
      expect(block).toContain('Permissions-Policy "camera=(), microphone=(), geolocation=()');
    }
  });

  const cspOf = (loc: string) => {
    const conf = read('deploy/nginx-eusam.conf');
    const start = conf.indexOf(loc);
    const block = conf.slice(start, conf.indexOf('\n    }', start));
    const m = block.match(/add_header Content-Security-Policy "([^"]+)"/);
    expect(m).not.toBeNull();
    return (m as RegExpMatchArray)[1];
  };

  it('the player page CSP is exactly the minimal set h5p-standalone needs (no app origin, no eval, no remote hosts)', () => {
    expect(cspOf('location ^~ /h5p-player/')).toBe(
      "sandbox allow-scripts; default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; " +
        "img-src 'self' data: blob:; media-src 'self' blob:; font-src 'self' data:; connect-src 'self'; " +
        "base-uri 'none'; form-action 'none'; frame-ancestors 'self'",
    );
    const csp = cspOf('location ^~ /h5p-player/');
    expect(csp).not.toContain('allow-same-origin');
    expect(csp).not.toContain('unsafe-eval');
    expect(csp).not.toMatch(/https?:/);
  });

  it('the content CSP keeps default-src none and no scripts beyond self, and no allow-same-origin', () => {
    const csp = cspOf('location ^~ /h5p-content/');
    expect(csp).toContain("sandbox allow-scripts; default-src 'none'; script-src 'self'");
    expect(csp).not.toContain('allow-same-origin');
    expect(csp).not.toContain('unsafe-eval');
  });

  it('the player denies camera, microphone and geolocation', () => {
    expect(read('deploy/nginx-eusam.conf')).toContain('Permissions-Policy "camera=(), microphone=(), geolocation=(), payment=(), usb=(), serial=(), bluetooth=()"');
  });

  it('production CORS lists named origins only: never null or *, so an opaque-origin frame gets no credentialed /api access', () => {
    const prod = read('backend/config/settings/production.py');
    expect(prod).toContain('CORS_ALLOW_ALL_ORIGINS = False');
    const line = prod.slice(prod.indexOf('CORS_ALLOWED_ORIGINS'), prod.indexOf('CORS_ALLOWED_ORIGINS') + 260);
    expect(line).not.toMatch(/\bnull\b/);
    // the content view is the only place that answers "*", and it reads no cookie
    expect(read('backend/api/courses/views_h5p.py')).toContain('response["Access-Control-Allow-Origin"] = "*"');
    expect(read('backend/api/courses/views_h5p.py')).not.toContain('Access-Control-Allow-Credentials');
  });

  it('the player page measures the container so the frame can shrink, and the build stops when the library is missing', () => {
    expect(read('frontend/public/h5p-player/player.js')).toContain('container.getBoundingClientRect().height');
    const vite = read('frontend/vite.config.ts');
    expect(vite).toContain('throw new Error(');
    expect(vite).toContain('`[h5p-player-assets] ${path.join(H5P_DIST, f)} not found');
    expect(vite).not.toContain('if (fs.existsSync(H5P_DIST)) fs.cpSync');
  });

  it('frontend/.npmrc has the one line ignore-scripts=true', () => {
    expect(read('frontend/.npmrc')).toBe('ignore-scripts=true\n');
  });
});
