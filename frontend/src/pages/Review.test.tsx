import { describe, expect, it, vi, beforeEach } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { HelmetProvider } from 'react-helmet-async';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import Review from './Review';
import { reviewQueueApi } from '@/api';

vi.mock('react-i18next', async (importOriginal) => {
  const actual = await importOriginal<typeof import('react-i18next')>();
  return {
    ...actual,
    useTranslation: () => ({
      t: (key: string, values?: Record<string, unknown>) => values ? `${key}:${JSON.stringify(values)}` : key,
      i18n: { language: 'en' },
    }),
  };
});

describe('review page', () => {
  beforeEach(() => vi.restoreAllMocks());

  function renderPage() {
    const client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
    return render(
      <HelmetProvider>
        <QueryClientProvider client={client}>
          <MemoryRouter initialEntries={['/review']}>
            <Review />
          </MemoryRouter>
        </QueryClientProvider>
      </HelmetProvider>,
    );
  }

  it('seeds, lists due cards, and sends the selected rating', async () => {
    vi.spyOn(reviewQueueApi, 'seed').mockResolvedValue({ data: { seeded: 1 } } as never);
    vi.spyOn(reviewQueueApi, 'today').mockResolvedValue({
      data: {
        items: [{ id: 7, source_type: 'card', source_id: 11, title: 'Fractions', course: 'Math', due_at: '2026-01-01T00:00:00Z', state: 1, reps: 0 }],
        caps: { new: 10, reviews: 30 },
        remaining: { new: 10, reviews: 30 },
        total_due: 1,
        new_due: 1,
        review_due: 0,
        backlog: 0,
        next_available_at: null,
      },
    } as never);
    const rate = vi.spyOn(reviewQueueApi, 'rate').mockResolvedValue({ data: { id: 7, due_at: '2026-01-01T00:10:00Z', state: 1, reps: 1 } } as never);

    renderPage();

    expect(await screen.findByText('Fractions')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: /reviewQueue\.ratings\.good/ }));
    await waitFor(() => expect(rate).toHaveBeenCalledWith(7, 3));
  });

  it('shows a clear unavailable state when the flag is off', async () => {
    vi.spyOn(reviewQueueApi, 'seed').mockRejectedValue({ response: { status: 404 } });
    vi.spyOn(reviewQueueApi, 'today');

    renderPage();

    expect(await screen.findByTestId('review-unavailable')).toBeTruthy();
  });
});
