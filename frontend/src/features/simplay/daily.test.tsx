import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import client from '@/api/client';
import DailyCard from './DailyCard';

let lang = 'en';
vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string) => {
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], lang === 'ar' ? ar : en);
      return typeof v === 'string' ? v : key;
    },
    i18n: { language: lang },
  }),
}));
vi.mock('@/api/client', () => ({ default: { get: vi.fn(), post: vi.fn() } }));

const daily = { date: '2026-12-07', scenario: 'marketing_budget_v2', seed: 4242, difficulty: 'standard', best: 0.5 };
const mount = () => render(<MemoryRouter><DailyCard /></MemoryRouter>);

beforeEach(() => {
  lang = 'en';
  vi.mocked(client.get).mockReset();
});

describe('DailyCard', () => {
  it('shows nothing when the server switch is off (404)', async () => {
    vi.mocked(client.get).mockRejectedValue({ response: { status: 404 } });
    const { container } = mount();
    await waitFor(() => expect(client.get).toHaveBeenCalled());
    expect(container.querySelector('[data-testid="daily-card"]')).toBeNull();
  });

  it('ignores an answer that is not a daily challenge', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: { scenarios: [] } });
    const { container } = mount();
    await waitFor(() => expect(client.get).toHaveBeenCalled());
    expect(container.querySelector('[data-testid="daily-card"]')).toBeNull();
  });

  it('links to the play page with the seed and shows the best score', async () => {
    vi.mocked(client.get).mockResolvedValue({ data: daily });
    mount();
    const link = await screen.findByText(en.simPlayV2.daily.play);
    expect(link.getAttribute('href')).toBe('/simulations/marketing-budget-v2/play?seed=4242&difficulty=standard');
    expect(screen.getByText('50%')).toBeTruthy();
  });

  it('loads the board for the same seed and marks the learner', async () => {
    vi.mocked(client.get).mockResolvedValueOnce({ data: daily }).mockResolvedValueOnce({
      data: { rows: [{ rank: 1, name: 'Hana', composite: 0.9, is_self: false }, { rank: 2, name: 'Sam', composite: 0.5, is_self: true }], me: { composite: 0.5, rank: 2 } },
    });
    mount();
    fireEvent.click(await screen.findByText(en.simPlayV2.daily.board));
    expect(await screen.findByText('Hana')).toBeTruthy();
    expect(screen.getByText(`Sam (${en.simPlayV2.daily.you})`)).toBeTruthy();
    expect(vi.mocked(client.get).mock.calls[1][1]).toEqual({ params: { scenario: 'marketing_budget_v2', seed: 4242, difficulty: 'standard' } });
  });

  it('renders Arabic and en/ar daily keys match', async () => {
    lang = 'ar';
    vi.mocked(client.get).mockResolvedValue({ data: { ...daily, best: null } });
    mount();
    expect(await screen.findByText(ar.simPlayV2.daily.title)).toBeTruthy();
    expect(Object.keys(ar.simPlayV2.daily).sort()).toEqual(Object.keys(en.simPlayV2.daily).sort());
  });
});
