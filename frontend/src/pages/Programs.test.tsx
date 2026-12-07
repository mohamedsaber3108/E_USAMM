import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import Programs from './Programs';
import { Navbar } from '@/components/Navbar';
import { programsApi } from '@/api';

let lang = 'en';

function translate(key: string, opts?: Record<string, unknown>) {
  const dict = lang === 'ar' ? ar : en;
  const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
  if (typeof v !== 'string') return key;
  return v.replace('{{count}}', String(opts?.count ?? ''));
}

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: translate,
    i18n: { language: lang, changeLanguage: vi.fn() },
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: null, isAuthenticated: false, isLoading: false, logout: vi.fn() }),
}));
vi.mock('@/contexts/ThemeContext', () => ({ useTheme: () => ({ theme: 'light', toggleTheme: vi.fn() }) }));
vi.mock('@/components/GlobalSearch', () => ({ default: () => null }));
vi.mock('@/components/CurrencySelector', () => ({ default: () => null }));
vi.mock('@/components/MasarIcon', () => ({ MasarIconCompact: () => null }));
vi.mock('@/api', async (orig) => {
  const actual = await orig<typeof import('@/api')>();
  return { ...actual, programsApi: { list: vi.fn(), detail: vi.fn(), enroll: vi.fn(), mine: vi.fn() } };
});

const listMock = programsApi.list as unknown as ReturnType<typeof vi.fn>;

const sample = [
  {
    slug: 'marketing-diploma', kind: 'diploma', title: 'Marketing Diploma', title_en: 'Marketing Diploma',
    title_ar: 'دبلوم التسويق', description: 'Learn marketing.', outcomes: [], level: 'beginner',
    duration_hours: 40, access_mode: 'free', item_count: 4,
  },
  {
    slug: 'paid-one', kind: 'training', title: 'Paid One', title_en: 'Paid One',
    title_ar: '', description: '', outcomes: [], level: '', duration_hours: null, access_mode: 'paid', item_count: 2,
  },
];

function wrap(ui: React.ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={['/programs']}>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  lang = 'en';
  listMock.mockReset();
});

describe('Programs list', () => {
  it('renders English cards with the paid badge', async () => {
    listMock.mockResolvedValue({ data: { results: sample } });
    wrap(<Programs />);
    expect(await screen.findByText('Marketing Diploma')).toBeTruthy();
    expect(screen.getByText(en.programs.paid)).toBeTruthy();
    expect(screen.getByText(en.programs.kindDiploma)).toBeTruthy();
  });

  it('renders Arabic title, Arabic strings and dir=rtl', async () => {
    lang = 'ar';
    listMock.mockResolvedValue({ data: { results: sample } });
    const { container } = wrap(<Programs />);
    expect(await screen.findByText('دبلوم التسويق')).toBeTruthy();
    expect(screen.getByText(ar.programs.title)).toBeTruthy();
    expect(container.querySelector('[dir="rtl"]')).not.toBeNull();
  });

  it('a 404 (flag off) shows the not-available text and no cards', async () => {
    listMock.mockRejectedValue({ response: { status: 404 } });
    wrap(<Programs />);
    expect(await screen.findByText(en.programs.unavailableTitle)).toBeTruthy();
    expect(screen.queryByText('Marketing Diploma')).toBeNull();
  });
});

describe('Navbar programs link', () => {
  it('is hidden when the API answers 404', async () => {
    listMock.mockRejectedValue({ response: { status: 404 } });
    wrap(<Navbar />);
    await vi.waitFor(() => expect(listMock).toHaveBeenCalled());
    const bar = screen.getByRole('menubar');
    expect(within(bar).queryByText(en.programs.nav)).toBeNull();
  });

  it('shows when the API answers', async () => {
    listMock.mockResolvedValue({ data: { results: sample } });
    wrap(<Navbar />);
    const link = await within(screen.getByRole('menubar')).findByText(en.programs.nav);
    expect(link.closest('a')).toHaveAttribute('href', '/programs');
  });
});

describe('programs strings', () => {
  it('Arabic has the same keys as English', () => {
    expect(Object.keys(ar.programs)).toEqual(Object.keys(en.programs));
  });
});
