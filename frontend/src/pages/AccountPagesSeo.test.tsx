import { describe, it, expect, vi } from 'vitest';
import { render, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { HelmetProvider } from 'react-helmet-async';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import seoEn from '@/i18n/modules/seo5.en.json';
import seoAr from '@/i18n/modules/seo5.ar.json';
import Login from './Login';
import Register from './Register';
import ForgotPassword from './ForgotPassword';
import Onboarding from './Onboarding';
import Notifications from './Notifications';

// Titles come from the real EN side file; other keys fall back to the key.
const fakeT = (key: string, d?: unknown) => {
  const hit = key.startsWith('seo5.') ? (seoEn.seo5 as Record<string, string>)[key.slice(5)] : undefined;
  return hit ?? (typeof d === 'string' ? d : key);
};

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: fakeT, i18n: { language: 'en', changeLanguage: vi.fn() } }),
}));
vi.mock('@/contexts/ThemeContext', () => ({ useTheme: () => ({ theme: 'light' }) }));
vi.mock('@/components/auth/SocialLoginButtons', () => ({ default: () => null }));
vi.mock('@/components/MasarCharacterFull', () => ({ MasarCharacterFull: () => null }));
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ login: vi.fn(), register: vi.fn(), forgotPassword: vi.fn(), user: null }),
}));
vi.mock('@/api/client', () => ({
  default: { get: vi.fn().mockReturnValue(new Promise(() => {})), post: vi.fn(), put: vi.fn() },
}));
vi.mock('@/api', () => ({
  legalApi: { getDocuments: vi.fn().mockResolvedValue({ data: [] }) },
  notificationsApi: {
    getAll: vi.fn().mockReturnValue(new Promise(() => {})),
    getUnreadCount: vi.fn().mockReturnValue(new Promise(() => {})),
    markAllRead: vi.fn(),
    markRead: vi.fn(),
  },
}));

const head = (sel: string) => document.head.querySelector(sel);

const cases: [string, string, () => JSX.Element, string][] = [
  ['/login', 'loginTitle', () => <Login />, 'Login'],
  ['/register', 'registerTitle', () => <Register />, 'Register'],
  ['/forgot-password', 'forgotPasswordTitle', () => <ForgotPassword />, 'ForgotPassword'],
  ['/onboarding', 'onboardingTitle', () => <Onboarding />, 'Onboarding'],
  ['/notifications', 'notificationsTitle', () => <Notifications />, 'Notifications'],
];

describe('account pages mount SEO with noindex', () => {
  it.each(cases)('%s renders a title and robots noindex (%s)', async (path, key, page) => {
    const qc = new QueryClient();
    render(
      <HelmetProvider>
        <QueryClientProvider client={qc}>
          <MemoryRouter initialEntries={[path]}>{page()}</MemoryRouter>
        </QueryClientProvider>
      </HelmetProvider>,
    );
    const want = (seoEn.seo5 as Record<string, string>)[key];
    await waitFor(() => expect(document.title).toBe(`${want} | E-USAM`));
    expect(head('meta[name="robots"]')?.getAttribute('content')).toBe('noindex, nofollow');
  });

  it('every EN title has an AR title', () => {
    expect(Object.keys(seoAr.seo5).sort()).toEqual(Object.keys(seoEn.seo5).sort());
    for (const v of Object.values(seoAr.seo5)) expect(v).toMatch(/[\u0600-\u06FF]/);
  });
});
