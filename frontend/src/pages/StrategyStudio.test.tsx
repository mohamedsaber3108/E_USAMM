import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { HelmetProvider } from 'react-helmet-async';
import StrategyStudio from './StrategyStudio';
import { strategyStudioApi } from '@/api/strategyStudio';

vi.mock('@/api/strategyStudio', () => ({
  strategyStudioApi: { list: vi.fn(), evaluate: vi.fn(), attempts: vi.fn() },
}));

const api = strategyStudioApi as unknown as Record<'list' | 'evaluate' | 'attempts', ReturnType<typeof vi.fn>>;

const memo = {
  kind: 'board_memo',
  title: { en: 'Board recommendation memo', ar: 'مذكرة' },
  summary: { en: 'One page.', ar: 'صفحة.' },
  evidence_label: { en: 'Evidence', ar: 'الدليل' },
  fields: [
    { key: 'decision', type: 'text', label: { en: 'The decision', ar: 'القرار' }, help: { en: '', ar: '' }, min_items: 0, min_words: 5, needs_number: false },
    { key: 'plan', type: 'items', label: { en: '90-day plan', ar: 'خطة' }, help: { en: '', ar: '' }, min_items: 3, min_words: 3, needs_number: false },
  ],
  rubric: [{ id: 'plan', label: { en: 'Plan is executable', ar: 'خطة' }, weight: 100 }],
};

function renderAt(path: string) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <HelmetProvider>
      <QueryClientProvider client={qc}>
        <MemoryRouter initialEntries={[path]}>
          <Routes>
            <Route path="/strategy-studio" element={<StrategyStudio />} />
            <Route path="/strategy-studio/:kind" element={<StrategyStudio />} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>
    </HelmetProvider>,
  );
}

describe('StrategyStudio (P28-14)', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    api.attempts.mockResolvedValue({ data: { results: [] } });
  });

  it('shows the unavailable message when the API answers 404 (flag off)', async () => {
    api.list.mockRejectedValue({ response: { status: 404 } });
    renderAt('/strategy-studio');
    expect(await screen.findByText('Strategy Studio is not open yet')).toBeTruthy();
  });

  it('lists the studios with a link to each', async () => {
    api.list.mockResolvedValue({ data: { results: [memo] } });
    renderAt('/strategy-studio');
    expect(await screen.findByText('Board recommendation memo')).toBeTruthy();
    expect(screen.getByRole('link', { name: 'Open' }).getAttribute('href')).toBe('/strategy-studio/board_memo');
  });

  it('renders the form with the minimum rows and shows the evidence check result', async () => {
    api.list.mockResolvedValue({ data: { results: [memo] } });
    api.evaluate.mockResolvedValue({
      data: {
        id: 1, kind: 'board_memo', language: 'en', status: 'needs_work', score: null, answers: {}, feedback: {},
        precheck: [{ field: 'decision', code: 'too_short', en: 'Decision needs 5 words.', ar: 'القرار' }], created_at: '2026-12-21T00:00:00Z',
      },
    });
    renderAt('/strategy-studio/board_memo');
    expect(await screen.findByLabelText('The decision')).toBeTruthy();
    expect(screen.getAllByPlaceholderText('Evidence')).toHaveLength(3);
    fireEvent.click(screen.getByRole('button', { name: 'Check my work' }));
    await waitFor(() => expect(api.evaluate).toHaveBeenCalledWith('board_memo', expect.any(Object), 'en'));
    expect(await screen.findByText('Decision needs 5 words.')).toBeTruthy();
  });
});
