import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import Practice from './Practice';

const api = vi.hoisted(() => ({ templates: vi.fn(), next: vi.fn(), fetchProblems: vi.fn() }));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => {
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], en);
      return typeof v === 'string' ? v : key;
    },
    i18n: { language: 'en' },
  }),
}));
vi.mock('@/api', () => ({
  practiceApi: { fetchProblems: api.fetchProblems, fetchProblem: vi.fn(), submit: vi.fn() },
  drillApi: { templates: api.templates, next: api.next },
}));
vi.mock('@/contexts/AuthContext', () => ({ useAuth: () => ({ isAuthenticated: true }) }));
vi.mock('@/components/SEO', () => ({ default: () => null }));

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <Practice />
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  api.templates.mockReset();
  api.next.mockReset();
  api.fetchProblems.mockReset();
  api.fetchProblems.mockResolvedValue({ data: [] });
});

describe('Practice page Drill tab', () => {
  it('hides the tabs when the templates route answers 404 (flag off)', async () => {
    api.templates.mockRejectedValue({ response: { status: 404 } });
    renderPage();
    await waitFor(() => expect(api.templates).toHaveBeenCalled());
    await screen.findByText(en.practice.empty);
    expect(screen.queryByRole('tab', { name: 'Drill' })).toBeNull();
    expect(screen.queryByRole('tab', { name: 'Library' })).toBeNull();
  });

  it('shows Library and Drill tabs; Library stays the default; Drill lists templates and opens an item', async () => {
    api.templates.mockResolvedValue({ data: [{ code: 'sum', family: 'mcq_param', title: 'Add numbers', estimated_seconds: 60 }] });
    api.next.mockResolvedValue({
      data: {
        id: 3, template: 'sum', family: 'mcq_param', title: 'Add numbers', stem: 'What is 1 + 1?', attempt_no: 1, hints_total: 0,
        inputs: { type: 'single_choice', options: [{ id: 'a', text: 'Two' }] },
      },
    });
    renderPage();
    const drill = await screen.findByRole('tab', { name: 'Drill' });
    expect(screen.getByRole('tab', { name: 'Library' }).getAttribute('aria-selected')).toBe('true');
    expect(screen.getByText(en.practice.empty)).toBeTruthy();
    fireEvent.click(drill);
    fireEvent.click(await screen.findByRole('button', { name: /Add numbers/ }));
    expect(await screen.findByText('What is 1 + 1?')).toBeTruthy();
    expect(api.next).toHaveBeenCalledWith('sum');
    expect(screen.queryByText(en.practice.empty)).toBeNull();
  });
});
