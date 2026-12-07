import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import LearnerInsightsCard from './LearnerInsightsCard';
import { analyticsApi } from '@/api';

let lang = 'en';
function translate(key: string, opts?: Record<string, unknown>) {
  const dict = lang === 'ar' ? ar : en;
  const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
  if (typeof v !== 'string') return key;
  return v.replace(/\{\{(\w+)\}\}/g, (_m, k) => String(opts?.[k] ?? ''));
}

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({ t: translate, i18n: { language: lang, changeLanguage: vi.fn() } }),
}));
vi.mock('@/api', async (orig) => {
  const actual = await orig<typeof import('@/api')>();
  return { ...actual, analyticsApi: { getMyInsights: vi.fn() } };
});

const get = analyticsApi.getMyInsights as unknown as ReturnType<typeof vi.fn>;

const on = {
  enabled: true,
  mastery: {
    concepts_tracked: 4,
    concepts_mastered: 1,
    average_mastery: 0.53,
    misconceptions: 2,
    weakest: [{ name_en: 'Loops', name_ar: 'الحلقات', p_mastery: 0.2 }],
  },
  time: { days: 30, minutes: 95 },
  review: { window_days: 14, days_reviewed: 5 },
};

function wrap() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <LearnerInsightsCard />
    </QueryClientProvider>,
  );
}

describe('LearnerInsightsCard', () => {
  beforeEach(() => {
    get.mockReset();
    lang = 'en';
  });

  it('shows nothing while the switch is off', async () => {
    get.mockResolvedValue({ data: { enabled: false } });
    wrap();
    await waitFor(() => expect(get).toHaveBeenCalled());
    expect(screen.queryByTestId('learner-insights')).toBeNull();
  });

  it('shows nothing when the call fails', async () => {
    get.mockRejectedValue(new Error('x'));
    wrap();
    await waitFor(() => expect(get).toHaveBeenCalled());
    expect(screen.queryByTestId('learner-insights')).toBeNull();
  });

  it('shows real numbers in English', async () => {
    get.mockResolvedValue({ data: on });
    wrap();
    expect(await screen.findByText('1 of 4 concepts mastered')).toBeTruthy();
    expect(screen.getByText('Study time, last 30 days: 95 minutes')).toBeTruthy();
    expect(screen.getByText('Review days, last 14 days: 5')).toBeTruthy();
    expect(screen.getByText('Loops (20%)')).toBeTruthy();
  });

  it('shows Arabic text and the Arabic concept name', async () => {
    lang = 'ar';
    get.mockResolvedValue({ data: on });
    wrap();
    expect(await screen.findByText('أتقنت 1 من 4 مفهومًا')).toBeTruthy();
    expect(screen.getByText('الحلقات (20%)')).toBeTruthy();
  });

  it('says so when no concept is tracked', async () => {
    get.mockResolvedValue({ data: { ...on, mastery: { ...on.mastery, concepts_tracked: 0, weakest: [] } } });
    wrap();
    expect(await screen.findByText(en.learnerInsights.noConcepts)).toBeTruthy();
  });
});
