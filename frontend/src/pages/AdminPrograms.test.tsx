import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import AdminPrograms from './AdminPrograms';
import client from '@/api/client';

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { is_staff: true, is_superuser: false }, isLoading: false, isAuthenticated: true }),
}));
// t() reads the real side files (ar7b), so the test sees the text the admin sees.
const lang = vi.hoisted(() => ({ current: 'en' }));
vi.mock('react-i18next', async () => {
  const en = (await import('@/i18n/modules/ar7b.en.json')).default as Record<string, unknown>;
  const ar = (await import('@/i18n/modules/ar7b.ar.json')).default as Record<string, unknown>;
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
vi.mock('@/api/client', () => ({ default: { get: vi.fn(), post: vi.fn(), patch: vi.fn() } }));

const api = client as unknown as Record<'get' | 'post' | 'patch', ReturnType<typeof vi.fn>>;

function wrap() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter><AdminPrograms /></MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  lang.current = 'en';
  api.get.mockResolvedValue({
    data: { count: 1, results: [{ id: 3, slug: 'p', title_en: 'Diploma', title_ar: 'دبلوم', status: 'draft', item_count: 2 }] },
  });
  api.post.mockResolvedValue({ data: {} });
});

describe('AdminPrograms', () => {
  it('lists programs and creates a draft', async () => {
    wrap();
    expect(await screen.findByText('Diploma')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'New program' }));
    const inputs = screen.getAllByRole('textbox');
    fireEvent.change(inputs[0], { target: { value: 'new-one' } });
    fireEvent.change(inputs[1], { target: { value: 'New one' } });
    fireEvent.click(screen.getByRole('button', { name: 'Save' }));
    await vi.waitFor(() =>
      expect(api.post).toHaveBeenCalledWith(
        '/programs/admin/programs/',
        expect.objectContaining({ slug: 'new-one', title_en: 'New one', status: 'draft' }),
      ),
    );
  });

  it('shows Arabic text, the Arabic title and right-to-left direction', async () => {
    lang.current = 'ar';
    const { container } = wrap();
    expect(await screen.findByText('دبلوم')).toBeTruthy();
    expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('البرامج');
    expect(screen.getByText('مسودة')).toBeTruthy();
    expect(screen.getByText('إعدادات المحاضرات', { selector: 'a' })).toBeTruthy();
    expect(container.firstElementChild?.getAttribute('dir')).toBe('rtl');
    fireEvent.click(screen.getByRole('button', { name: 'برنامج جديد' }));
    fireEvent.click(screen.getByRole('button', { name: 'إضافة عنصر' }));
    expect(screen.getByRole('button', { name: 'حذف العنصر رقم 1' })).toBeTruthy();
    expect(screen.getByRole('button', { name: 'حفظ' })).toBeTruthy();
  });
});
