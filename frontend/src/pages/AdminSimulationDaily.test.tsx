import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import AdminSimulationDaily from './AdminSimulationDaily';
import client from '@/api/client';

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { is_staff: true, is_superuser: false }, isLoading: false, isAuthenticated: true }),
}));
// t() reads the real side files (ar7c), so the test sees the text the admin sees.
const lang = vi.hoisted(() => ({ current: 'en' }));
vi.mock('react-i18next', async () => {
  const en = (await import('@/i18n/modules/ar7c.en.json')).default as Record<string, unknown>;
  const ar = (await import('@/i18n/modules/ar7c.ar.json')).default as Record<string, unknown>;
  const look = (tree: Record<string, unknown>, key: string) =>
    key.split('.').reduce<unknown>((n, p) => (n && typeof n === 'object' ? (n as Record<string, unknown>)[p] : undefined), tree);
  return {
    useTranslation: () => ({
      t: (k: string, vars?: Record<string, string>) => {
        const v = look(lang.current === 'ar' ? ar : en, k);
        if (typeof v !== 'string') return k;
        return v.replace(/\{\{(\w+)\}\}/g, (_m, name) => String(vars?.[name] ?? ''));
      },
      i18n: { language: lang.current, dir: () => (lang.current === 'ar' ? 'rtl' : 'ltr') },
    }),
  };
});
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }));
vi.mock('@/api/client', () => ({ default: { get: vi.fn(), post: vi.fn() } }));

const api = client as unknown as Record<'get' | 'post', ReturnType<typeof vi.fn>>;

function wrap() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter><AdminSimulationDaily /></MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  lang.current = 'en';
  api.get.mockResolvedValue({
    data: {
      enabled: false,
      days: [{ date: '2026-12-11', scenario: 'marketing_budget_v2', seed: 5, difficulty: 'standard', stored: false }],
      scenarios: ['marketing_budget_v2'],
      difficulties: ['easy', 'standard', 'hard'],
    },
  });
  api.post.mockResolvedValue({ data: {} });
});

describe('AdminSimulationDaily', () => {
  it('shows Arabic text, translated levels and right-to-left direction', async () => {
    lang.current = 'ar';
    const { container } = wrap();
    expect(await screen.findByText('عادي')).toBeTruthy();
    expect(screen.getByTestId('daily-flag').textContent).toContain('المفتاح مغلق');
    expect(screen.getByRole('button', { name: /^تعديل/ })).toBeTruthy();
    expect(container.firstElementChild?.getAttribute('dir')).toBe('rtl');
  });

  it('shows the pick and says learners cannot see it while the switch is off', async () => {
    wrap();
    expect(await screen.findByText('marketing_budget_v2')).toBeTruthy();
    expect(screen.getByTestId('daily-flag').textContent).toContain('switch is off');
  });

  it('needs a reason, then posts the override', async () => {
    wrap();
    fireEvent.click(await screen.findByRole('button', { name: /^Override/ }));
    const save = screen.getByRole('button', { name: 'Save override' }) as HTMLButtonElement;
    expect(save.disabled).toBe(true);
    fireEvent.change(screen.getByLabelText('Reason'), { target: { value: 'launch day' } });
    fireEvent.change(screen.getByLabelText('Difficulty'), { target: { value: 'hard' } });
    fireEvent.click(save);
    await vi.waitFor(() =>
      expect(api.post).toHaveBeenCalledWith('/simulations/admin/daily/', {
        date: '2026-12-11', scenario: 'marketing_budget_v2', difficulty: 'hard', reason: 'launch day',
      }),
    );
  });
});
