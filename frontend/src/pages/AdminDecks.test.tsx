import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { adminDecksApi } from '@/api/decks';
import AdminDecks from './AdminDecks';
import e6En from '@/i18n/modules/e6.en.json';
import e6Ar from '@/i18n/modules/e6.ar.json';

let lang = 'en';

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: lang } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/api/decks', () => ({
  adminDecksApi: { list: vi.fn(), approve: vi.fn(), setStatus: vi.fn() },
}));

const api = adminDecksApi as unknown as Record<string, ReturnType<typeof vi.fn>>;
const row = (o: object) => ({
  id: 1, title: 'Lecture 1', title_ar: 'المحاضرة 1', status: 'draft', ai_generated: false, approved_at: null,
  program: 3, program_title: 'Diploma', program_title_ar: 'دبلوم', course_title: null, card_count: 4, updated_at: '', ...o,
});

function wrap() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter><AdminDecks /></MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  lang = 'en';
  Object.values(api).forEach((f) => f.mockReset());
});

describe('AdminDecks', () => {
  it('lists decks and approves an AI draft', async () => {
    api.list.mockResolvedValue({ data: [row({ id: 7, ai_generated: true, title: 'AI deck' }), row({ id: 8 })] });
    api.approve.mockResolvedValue({ data: {} });
    wrap();
    fireEvent.click(await screen.findByTestId('e6-approve-7'));
    await waitFor(() => expect(api.approve).toHaveBeenCalledWith(7));
    expect(screen.queryByTestId('e6-approve-8')).toBeNull();
    expect(screen.getByTestId('e6-toggle-8').textContent).toBe(e6En.e6.publish);
  });

  it('publishes a non-AI draft with a status change', async () => {
    api.list.mockResolvedValue({ data: [row({})] });
    api.setStatus.mockResolvedValue({ data: {} });
    wrap();
    fireEvent.click(await screen.findByTestId('e6-toggle-1'));
    await waitFor(() => expect(api.setStatus).toHaveBeenCalledWith(1, 'published'));
  });

  it('shows the Arabic titles in Arabic', async () => {
    lang = 'ar';
    api.list.mockResolvedValue({ data: [row({})] });
    wrap();
    expect(await screen.findByText('المحاضرة 1')).toBeTruthy();
    expect(screen.getByText('دبلوم')).toBeTruthy();
    expect(screen.getByText(e6Ar.e6.colProgram)).toBeTruthy();
  });

  it('shows the off and denied messages', async () => {
    api.list.mockRejectedValue({ response: { status: 404 } });
    wrap();
    expect(await screen.findByTestId('e6-off')).toBeTruthy();
  });

  it('shows the denied message on 403', async () => {
    api.list.mockRejectedValue({ response: { status: 403 } });
    wrap();
    expect(await screen.findByTestId('e6-denied')).toBeTruthy();
  });
});
