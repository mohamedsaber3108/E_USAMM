import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { adminDecksApi } from '@/api/decks';
import AdminDecks from './AdminDecks';
import { ADMIN_NAV_GROUPS, isNavItemVisible } from '@/admin/design/navConfig';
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

  it('unpublishes a published AI deck', async () => {
    api.list.mockResolvedValue({ data: [row({ id: 9, ai_generated: true, status: 'published', approved_at: 'x' })] });
    api.setStatus.mockResolvedValue({ data: {} });
    wrap();
    const b = await screen.findByTestId('e6-toggle-9');
    expect(b.textContent).toBe(e6En.e6.unpublish);
    expect(screen.queryByTestId('e6-approve-9')).toBeNull();
    fireEvent.click(b);
    await waitFor(() => expect(api.setStatus).toHaveBeenCalledWith(9, 'draft'));
  });

  it('has no Publish button on a draft AI deck', async () => {
    api.list.mockResolvedValue({ data: [row({ id: 7, ai_generated: true })] });
    wrap();
    await screen.findByTestId('e6-approve-7');
    expect(screen.queryByTestId('e6-toggle-7')).toBeNull();
  });

  it.each(['needs_approval', 'empty_deck', 'quality_gate_failed'])('shows the server code %s', async (code) => {
    api.list.mockResolvedValue({ data: [row({ id: 7, ai_generated: true })] });
    api.approve.mockRejectedValue({ response: { status: 400, data: { code } } });
    wrap();
    fireEvent.click(await screen.findByTestId('e6-approve-7'));
    const msg = (e6En.e6 as Record<string, string>)[`err_${code}`];
    expect((await screen.findByTestId('e6-error')).textContent).toBe(msg);
    expect((e6Ar.e6 as Record<string, string>)[`err_${code}`]).toBeTruthy();
  });

  it('shows the general message for an unknown code', async () => {
    api.list.mockResolvedValue({ data: [row({})] });
    api.setStatus.mockRejectedValue({ response: { status: 500 } });
    wrap();
    fireEvent.click(await screen.findByTestId('e6-toggle-1'));
    expect((await screen.findByTestId('e6-error')).textContent).toBe(e6En.e6.actionError);
  });

  it('explains a disabled Approve at 0 cards', async () => {
    api.list.mockResolvedValue({ data: [row({ id: 7, ai_generated: true, card_count: 0 })] });
    wrap();
    const b = (await screen.findByTestId('e6-approve-7')) as HTMLButtonElement;
    expect(b.disabled).toBe(true);
    expect(screen.getByTestId('e6-hint-7').textContent).toBe(e6En.e6.approveNeedsCards);
  });

  it('nav entry is hidden while DECKS_ENABLED is off and shown when on', () => {
    const items = ADMIN_NAV_GROUPS.flatMap((g) => g.items).filter((i) => i.path === '/admin/decks');
    expect(items).toHaveLength(1);
    expect(isNavItemVisible(items[0], () => false)).toBe(false);
    expect(isNavItemVisible(items[0], (f) => f === 'DECKS_ENABLED')).toBe(true);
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
