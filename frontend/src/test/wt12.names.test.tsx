// WT-12: every control on the public pages / , /courses, /pricing, the Footer and the Masar companion
// has an accessible name, in EN and AR. S0 list = what fails here before the fix.
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, act, waitFor, within, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import { makeT, isMissing, unnamedControls, axeNameViolations, type Lang } from '@/test/accessibleNames';
import { Footer } from '@/components/Footer';
import MasarCompanion from '@/components/MasarCompanion';
import Landing from '@/pages/Landing';
import CourseCatalog from '@/pages/CourseCatalog';
import Pricing from '@/pages/Pricing';

const env = vi.hoisted(() => ({ lang: 'en', authed: false, nudges: [] as unknown[] }));

vi.stubGlobal('IntersectionObserver', class {
  observe() {}
  unobserve() {}
  disconnect() {}
});

vi.mock('react-i18next', async () => {
  const { makeT: mk } = await import('@/test/accessibleNames');
  return {
    useTranslation: () => ({ t: mk(env.lang as Lang), i18n: { language: env.lang, dir: () => (env.lang === 'ar' ? 'rtl' : 'ltr') } }),
  };
});
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: env.authed ? { id: 1, first_name: 'A' } : null, isAuthenticated: env.authed }),
}));
vi.mock('@/contexts/CookieConsentContext', () => ({ useCookieConsent: () => ({ openPreferences: () => {} }) }));
vi.mock('@/contexts/CurrencyContext', () => ({
  useCurrency: () => ({
    formatFromBase: (n: number) => String(n),
    isDisplayOnly: false,
    displayCurrency: 'USD',
    currency: 'USD',
    setCurrency: () => {},
    currencies: ['USD'],
  }),
}));
vi.mock('@/hooks/useSmartNudges', () => ({
  useSmartNudges: () => ({ nudges: env.nudges, dismiss: () => {}, actionTaken: () => {}, isLoading: false }),
}));
vi.mock('@/components/MasarCharacterFull', () => ({ MasarCharacterFull: () => null }));
vi.mock('@/components/MasarCharacter', () => ({ MasarCharacter: () => null, MasarCharacterMini: () => null }));
vi.mock('@/components/SEO', () => ({
  default: () => null,
  buildOrganizationJsonLd: () => ({}),
  buildWebSiteJsonLd: () => ({}),
}));
vi.mock('@/components/BundlesSection', () => ({ default: () => null }));
vi.mock('@/components/ExploreCoursesModal', () => ({ ExploreCoursesModal: () => null }));
vi.mock('@/components/CoursePrice', () => ({ CoursePrice: () => null }));
vi.mock('@/api/client', () => ({
  default: { get: vi.fn().mockResolvedValue({ data: [] }) },
}));
vi.mock('@/api', () => ({
  coursesApi: { fetchAll: vi.fn().mockResolvedValue({ data: { results: [] } }) },
  categoriesApi: { fetchAll: vi.fn().mockResolvedValue({ data: [{ id: 1, name: 'Cat', subcategories: [] }] }) },
  landingSectionsApi: { fetch: vi.fn().mockRejectedValue(new Error('down')) },
}));

window.matchMedia = vi.fn().mockImplementation((query: string) => ({
  matches: false, media: query, onchange: null,
  addListener: vi.fn(), removeListener: vi.fn(), addEventListener: vi.fn(), removeEventListener: vi.fn(), dispatchEvent: vi.fn(),
})) as unknown as typeof window.matchMedia;

function wrap(ui: JSX.Element, path = '/') {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={[path]}>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );
}

async function expectNamed(container: HTMLElement) {
  expect(unnamedControls(container)).toEqual([]);
  expect(await axeNameViolations(container)).toEqual([]);
}

const LANGS: Lang[] = ['en', 'ar'];

beforeEach(() => {
  env.authed = false;
  env.nudges = [];
  localStorage.clear();
  sessionStorage.setItem('usam-landing-intro-seen', '1');
});

// Exact strings from wt-12.en.json and wt-12.ar.json. A raw key or an empty name fails these.
const S: Record<Lang, Record<string, string>> = {
  en: { masarClose: 'Close Masar', masarTopic: 'Topic', masarName: 'Masar', dismiss: 'Dismiss', catalogSearch: 'Search courses' },
  ar: { masarClose: 'إغلاق مسار', masarTopic: 'الموضوع', masarName: 'مسار', dismiss: 'إخفاء', catalogSearch: 'ابحث في الدورات' },
};

describe('WT-12 side file keys', () => {
  it.each(Object.keys(S.en))('wt12.%s has the exact en and ar text', (name) => {
    const key = `wt12.${name}`;
    expect(isMissing('en', key)).toBe(false);
    expect(isMissing('ar', key)).toBe(false);
    expect(makeT('en')(key)).toBe(S.en[name]);
    expect(makeT('ar')(key)).toBe(S.ar[name]);
  });
});

describe.each(LANGS)('WT-12 accessible names (%s)', (lang) => {
  beforeEach(() => {
    env.lang = lang;
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it('Footer', async () => {
    const { container } = wrap(<Footer />);
    await expectNamed(container);
  });

  it('Landing', async () => {
    const { container } = wrap(<Landing />);
    await waitFor(() => expect(container.querySelector('section')).not.toBeNull());
    await expectNamed(container);
  });

  it('CourseCatalog', async () => {
    const { container } = wrap(<CourseCatalog />, '/courses');
    await waitFor(() => expect(container.querySelector('aside')).not.toBeNull());
    expect(within(container).getAllByLabelText(S[lang].catalogSearch).length).toBeGreaterThan(0);
    await expectNamed(container);
  });

  it('CourseCatalog: Masar banner dismiss button', async () => {
    env.authed = true;
    const { container } = wrap(<CourseCatalog />, '/courses');
    await waitFor(() => expect(within(container).getByRole('button', { name: S[lang].dismiss })).toBeTruthy());
    await expectNamed(container);
  });

  it('Pricing', async () => {
    const { container } = wrap(<Pricing />, '/pricing');
    await waitFor(() => expect(container.querySelector('h1')).not.toBeNull());
    await expectNamed(container);
  });

  it('MasarCompanion: floating button', async () => {
    env.authed = true;
    const { container } = wrap(<MasarCompanion />, '/about');
    expect(within(container).getByRole('button', { name: S[lang].masarName })).toBeTruthy();
    await expectNamed(container);
  });

  it('MasarCompanion: FAQ chat panel', async () => {
    vi.useFakeTimers();
    const { container } = wrap(<MasarCompanion />, '/');
    await act(async () => {
      vi.advanceTimersByTime(3100);
    });
    expect(container.ownerDocument.body.textContent).toContain(lang === 'ar' ? 'مسار' : 'Masar');
    vi.useRealTimers(); // axe needs real timers
    const body = within(container.ownerDocument.body);
    expect(body.getByRole('button', { name: S[lang].masarClose })).toBeTruthy();
    const dots = [1, 2, 3].map((n) => body.getByRole('button', { name: `${S[lang].masarTopic} ${n}` }));
    expect(dots.map((d) => d.getAttribute('aria-current'))).toEqual(['step', null, null]);
    fireEvent.click(dots[1]);
    expect(dots.map((d) => d.getAttribute('aria-current'))).toEqual([null, 'step', null]);
    await expectNamed(container.ownerDocument.body);
  });

  it('MasarCompanion: celebration card', async () => {
    env.authed = true;
    const { container } = wrap(<MasarCompanion />, '/about');
    await act(async () => {
      window.dispatchEvent(new CustomEvent('platform:character', { detail: { type: 'lesson_completed' } }));
    });
    await waitFor(() => expect(container.ownerDocument.body.textContent).toMatch(/Nicely done|عمل رائع/));
    expect(within(container.ownerDocument.body).getByRole('button', { name: S[lang].masarClose })).toBeTruthy();
    await expectNamed(container.ownerDocument.body);
  });

  it('MasarCompanion: nudge card with a button', async () => {
    env.authed = true;
    vi.useFakeTimers();
    const { container } = wrap(<MasarCompanion />, '/dashboard');
    await act(async () => {
      vi.advanceTimersByTime(3100);
    });
    expect(container.ownerDocument.body.textContent).toMatch(/Continue Learning|متابعة التعلم/);
    vi.useRealTimers(); // axe needs real timers
    expect(within(container.ownerDocument.body).getByRole('button', { name: S[lang].masarClose })).toBeTruthy();
    await expectNamed(container.ownerDocument.body);
  });
});
