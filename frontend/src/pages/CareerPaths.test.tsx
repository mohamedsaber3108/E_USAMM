import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import { careersApi } from '@/api';
import CareerPaths from './CareerPaths';

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string) => {
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], en);
      return typeof v === 'string' ? v : key;
    },
    i18n: { language: 'en' },
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/api', async (orig) => ({
  ...(await orig<typeof import('@/api')>()),
  careersApi: { fetchGoals: vi.fn() },
}));

const renderPage = () =>
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <MemoryRouter><CareerPaths /></MemoryRouter>
    </QueryClientProvider>,
  );

describe('CareerPaths page', () => {
  it('shows the empty state for the paginated shape with no results', async () => {
    vi.mocked(careersApi.fetchGoals).mockResolvedValue({
      data: { count: 0, next: null, previous: null, results: [] },
    } as never);
    renderPage();
    expect(await screen.findByText(en.careerPaths.noResults)).toBeTruthy();
  });

  it('lists goals from the paginated shape', async () => {
    vi.mocked(careersApi.fetchGoals).mockResolvedValue({
      data: {
        count: 1, next: null, previous: null,
        results: [{ id: 1, slug: 'pm', title: 'Product Manager', difficulty_level: 'beginner', color_hex: '#000000', skills_required: ['SQL'], career_paths: [] }],
      },
    } as never);
    renderPage();
    expect(await screen.findByText('Product Manager')).toBeTruthy();
  });

  it('still accepts a plain array', async () => {
    vi.mocked(careersApi.fetchGoals).mockResolvedValue({ data: [] } as never);
    renderPage();
    expect(await screen.findByText(en.careerPaths.noResults)).toBeTruthy();
  });

  it('has Arabic text for the empty state and the my-path page', () => {
    expect(ar.careerPaths.noResults).toBeTruthy();
    expect(ar.myCareerPath.emptyTitle).not.toBe(en.myCareerPath.emptyTitle);
  });
});
