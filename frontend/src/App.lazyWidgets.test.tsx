import { describe, it, expect, vi, afterEach, beforeEach } from 'vitest';
import { render, screen, cleanup } from '@testing-library/react';

// WT-18a: mounts the real App with the heavy parts mocked. The three widgets are mocked so that the
// static import in App.tsx works. For the failing cases the mocks are replaced after App is loaded
// with factories that throw, which is what a failed chunk download looks like to the dynamic import().
function widgetMock(name: 'MasarCompanion' | 'PWAPrompt' | 'WelcomeOverlay') {
  return { default: () => <p>{`${name} ready`}</p> };
}

vi.mock('@/components/MasarCompanion', () => widgetMock('MasarCompanion'));
vi.mock('@/components/PWAPrompt', () => widgetMock('PWAPrompt'));
vi.mock('@/components/WelcomeOverlay', () => widgetMock('WelcomeOverlay'));
vi.mock('@/components/Navbar', () => ({ Navbar: () => <p>navbar</p> }));
vi.mock('@/components/Footer', () => ({ Footer: () => <p>footer</p> }));
vi.mock('@/components/CookieConsentBanner', () => ({ default: () => null }));
vi.mock('@/components/TourEngine', () => ({ TourEngine: () => null }));
vi.mock('@/contexts/TourContext', () => ({ TourProvider: ({ children }: { children: React.ReactNode }) => <>{children}</> }));
vi.mock('@/contexts/AuthContext', () => ({
  AuthProvider: ({ children }: { children: React.ReactNode }) => <>{children}</>,
  useAuth: () => ({ user: null, isAuthenticated: false, isLoading: false }),
}));
vi.mock('./pages/Landing', () => ({ default: () => <h1>landing page</h1> }));

async function mountApp(env: Record<string, string>, failChunks: boolean) {
  for (const [k, v] of Object.entries(env)) vi.stubEnv(k, v);
  vi.resetModules();
  for (const name of ['MasarCompanion', 'PWAPrompt', 'WelcomeOverlay'] as const) {
    vi.doMock(`@/components/${name}`, () => widgetMock(name)); // static import in App.tsx always works
  }
  const { default: App } = await import('./App');
  for (const name of ['MasarCompanion', 'PWAPrompt', 'WelcomeOverlay'] as const) {
    vi.doMock(`@/components/${name}`, () => {
      if (failChunks) throw new Error(`chunk failed: ${name}`);
      return widgetMock(name);
    });
  }
  render(<App />);
}

beforeEach(() => {
  window.matchMedia = ((query: string) => ({
    matches: false, media: query, onchange: null,
    addEventListener: () => {}, removeEventListener: () => {}, addListener: () => {}, removeListener: () => {}, dispatchEvent: () => false,
  })) as unknown as typeof window.matchMedia;
  vi.spyOn(console, 'error').mockImplementation(() => {});
});

afterEach(() => {
  cleanup();
  vi.unstubAllEnvs();
  vi.restoreAllMocks();
});

describe('WT-18a App with the three widgets', () => {
  it('lazy off: widgets are the eager imports and render', async () => {
    vi.stubEnv('VITE_WT_LAZY_WIDGETS', '');
    await mountApp({}, true); // a failing second evaluation must not matter: nothing is imported late
    expect(await screen.findByText('landing page')).toBeTruthy();
    expect(await screen.findByText('MasarCompanion ready')).toBeTruthy();
    expect(await screen.findByText('PWAPrompt ready')).toBeTruthy();
  });

  it('lazy on + boundary on: widgets load as chunks and render', async () => {
    await mountApp({ VITE_WT_LAZY_WIDGETS: 'true', VITE_WT_ERROR_BOUNDARY: 'true' }, false);
    expect(await screen.findByText('landing page')).toBeTruthy();
    expect(await screen.findByText('MasarCompanion ready')).toBeTruthy();
    expect(await screen.findByText('PWAPrompt ready')).toBeTruthy();
  });

  it('lazy on + boundary on + failed chunks: page stays, widgets render nothing', async () => {
    await mountApp({ VITE_WT_LAZY_WIDGETS: 'true', VITE_WT_ERROR_BOUNDARY: 'true' }, true);
    expect(await screen.findByText('landing page')).toBeTruthy();
    await vi.waitFor(() => expect(console.error).toHaveBeenCalled());
    expect(screen.queryByText('MasarCompanion ready')).toBeNull();
    expect(screen.queryByText('PWAPrompt ready')).toBeNull();
  });

  it('lazy on + boundary OFF + failed chunks: app still renders (local catch), logs once per widget', async () => {
    await mountApp({ VITE_WT_LAZY_WIDGETS: 'true', VITE_WT_ERROR_BOUNDARY: '' }, true);
    expect(await screen.findByText('landing page')).toBeTruthy();
    expect(screen.getByText('navbar')).toBeTruthy();
    await vi.waitFor(() => {
      const logged = vi.mocked(console.error).mock.calls.filter((c) => String(c[0]).includes('[WT-18a] widget chunk failed'));
      expect(logged.map((c) => String(c[0])).sort()).toEqual([
        '[WT-18a] widget chunk failed to load: MasarCompanion',
        '[WT-18a] widget chunk failed to load: PWAPrompt',
      ]);
    });
    expect(screen.queryByText('MasarCompanion ready')).toBeNull();
  });
});
