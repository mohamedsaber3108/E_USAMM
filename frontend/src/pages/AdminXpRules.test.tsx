import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import AdminXpRules from './AdminXpRules';
import { adminApi } from '@/api/admin';

let mockUser: { is_staff: boolean; is_superuser: boolean } | null = null;

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: mockUser, isLoading: false }),
}));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'en' } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/api/admin', () => ({
  adminApi: { xpRules: { list: vi.fn(), update: vi.fn() } },
}));

const rule = (id: number, xp = 10, active = true) => ({
  id, verb: `verb_${id}`, conditions: {}, xp, active, order: id, updated_at: new Date().toISOString(),
});
const list = { data: { results: [rule(1), rule(2, 20, false)], min: 0, max: 1000 } };

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={['/admin/xp-rules']}>
        <Routes>
          <Route path="/admin/xp-rules" element={<AdminXpRules />} />
          <Route path="/" element={<div data-testid="home">Home</div>} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const keysDeep = (o: Record<string, unknown>, p = ''): string[] =>
  Object.entries(o).flatMap(([k, v]) =>
    v && typeof v === 'object' ? keysDeep(v as Record<string, unknown>, `${p}${k}.`) : [`${p}${k}`],
  );

async function openEdit(id: number) {
  await screen.findByTestId(`xp-${id}`);
  fireEvent.click(screen.getByTestId(`edit-${id}`));
}

describe('AdminXpRules', () => {
  beforeEach(() => {
    mockUser = { is_staff: true, is_superuser: false };
    vi.mocked(adminApi.xpRules.list).mockReset();
    vi.mocked(adminApi.xpRules.update).mockReset();
    vi.mocked(adminApi.xpRules.list).mockResolvedValue(list as never);
  });

  it('has the same keys in en and ar', () => {
    const e = keysDeep((en as Record<string, Record<string, unknown>>).adminXpRules).sort();
    const a = keysDeep((ar as Record<string, Record<string, unknown>>).adminXpRules).sort();
    expect(a).toEqual(e);
  });

  it('lists the rules from the api', async () => {
    renderPage();
    await screen.findByTestId('xp-1');
    expect(screen.getByTestId('xp-2').textContent).toContain('adminXpRules.inactive');
    expect(screen.getByRole('note').textContent).toBe('adminXpRules.notRead');
  });

  it('refuses a value outside 0 to 1000 and does not call the api', async () => {
    renderPage();
    await openEdit(1);
    fireEvent.change(screen.getByLabelText('adminXpRules.reasonLabel'), { target: { value: 'why' } });
    for (const bad of ['1001', '-1', '1.5', '']) {
      fireEvent.change(screen.getByLabelText('adminXpRules.xpLabel'), { target: { value: bad } });
      fireEvent.click(screen.getByText('adminXpRules.save'));
      expect((await screen.findByRole('alert')).textContent).toBe('adminXpRules.rangeError');
    }
    expect(adminApi.xpRules.update).not.toHaveBeenCalled();
  });

  it('needs a reason', async () => {
    renderPage();
    await openEdit(1);
    fireEvent.click(screen.getByText('adminXpRules.save'));
    expect((await screen.findByRole('alert')).textContent).toBe('adminXpRules.reasonRequired');
    expect(adminApi.xpRules.update).not.toHaveBeenCalled();
  });

  it('saves xp and active with the reason', async () => {
    vi.mocked(adminApi.xpRules.update).mockResolvedValue({ data: rule(1, 55, false) } as never);
    renderPage();
    await openEdit(1);
    fireEvent.change(screen.getByLabelText('adminXpRules.xpLabel'), { target: { value: '55' } });
    fireEvent.click(screen.getByLabelText('adminXpRules.activeLabel'));
    fireEvent.change(screen.getByLabelText('adminXpRules.reasonLabel'), { target: { value: ' owner asked ' } });
    fireEvent.click(screen.getByText('adminXpRules.save'));
    await waitFor(() =>
      expect(adminApi.xpRules.update).toHaveBeenCalledWith(1, { xp: 55, active: false, reason: 'owner asked' }),
    );
    expect(await screen.findByText('adminXpRules.saved')).toBeDefined();
  });

  it('shows the server text when the save fails', async () => {
    vi.mocked(adminApi.xpRules.update).mockRejectedValue({ response: { status: 400, data: { detail: 'Nope.' } } });
    renderPage();
    await openEdit(1);
    fireEvent.change(screen.getByLabelText('adminXpRules.reasonLabel'), { target: { value: 'x' } });
    fireEvent.click(screen.getByText('adminXpRules.save'));
    expect((await screen.findByRole('alert')).textContent).toBe('Nope.');
  });

  it('shows an error when the list fails', async () => {
    vi.mocked(adminApi.xpRules.list).mockRejectedValue(new Error('boom'));
    renderPage();
    expect(await screen.findByText('adminXpRules.loadFailed')).toBeDefined();
  });

  it('sends a non-staff user home and makes no call', () => {
    mockUser = { is_staff: false, is_superuser: false };
    renderPage();
    expect(screen.getByTestId('home')).toBeDefined();
    expect(adminApi.xpRules.list).not.toHaveBeenCalled();
  });
});
