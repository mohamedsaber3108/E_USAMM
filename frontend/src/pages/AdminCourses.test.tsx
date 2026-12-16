import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import AdminCourses from './AdminCourses';
import client from '@/api/client';

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { is_staff: true, is_superuser: false }, isLoading: false, isAuthenticated: true }),
}));
// t() reads the real side files (ar6a), so the test sees the text the admin sees.
const lang = vi.hoisted(() => ({ current: 'en' }));
vi.mock('react-i18next', async () => {
  const en = (await import('@/i18n/modules/ar6a.en.json')).default as Record<string, unknown>;
  const ar = (await import('@/i18n/modules/ar6a.ar.json')).default as Record<string, unknown>;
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
import { toast } from 'sonner';
vi.mock('@/api/client', () => ({ default: { get: vi.fn(), post: vi.fn(), patch: vi.fn() } }));

const api = client as unknown as { get: ReturnType<typeof vi.fn>; post: ReturnType<typeof vi.fn>; patch: ReturnType<typeof vi.fn> };
const draft = {
  id: 5, title: 'Draft course', slug: 'draft-course', status: 'draft', is_published: false, difficulty: 'beginner',
  category: 'Prog', total_cards: 3, total_points: 30, created_at: '2026-12-01T00:00:00Z', learning_mode: 'browse',
};

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <AdminCourses />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  lang.current = 'en';
  api.get.mockImplementation((url: string) =>
    Promise.resolve({ data: url === '/admin/courses/' ? { count: 1, results: [draft] } : [] }));
  api.post.mockResolvedValue({ data: {} });
  api.patch.mockResolvedValue({ data: {} });
});

describe('AdminCourses repair', () => {
  it('lists courses from the staff list, drafts included', async () => {
    renderPage();
    expect(await screen.findByText('Draft course')).toBeTruthy();
    expect(api.get).toHaveBeenCalledWith('/admin/courses/');
    expect(api.get).not.toHaveBeenCalledWith('/courses/');
  });

  it('publish posts to the status endpoint by id', async () => {
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: 'Publish: Draft course' }));
    await waitFor(() => expect(api.post).toHaveBeenCalledWith('/admin/courses/5/status/', { status: 'published' }));
    expect(api.patch).not.toHaveBeenCalledWith('/courses/draft-course/', expect.anything());
  });

  it('the learning mode select patches the mode endpoint', async () => {
    renderPage();
    const select = await screen.findByRole('combobox', { name: 'Learning mode: Draft course' });
    fireEvent.change(select, { target: { value: 'guided' } });
    await waitFor(() => expect(api.patch).toHaveBeenCalledWith('/admin/courses/5/learning-mode/', { learning_mode: 'guided' }));
  });

  it('the Django admin link points at /admin/, not /api/admin/', async () => {
    renderPage();
    await screen.findByText('Draft course');
    const link = document.querySelector('a[href*="/courses/course/5/change/"]');
    expect(link?.getAttribute('href')).toBe('/admin/courses/course/5/change/');
  });

  it('says when the list is capped', async () => {
    api.get.mockImplementation((url: string) =>
      Promise.resolve({ data: url === '/admin/courses/' ? { count: 812, limit: 500, results: [draft] } : [] }));
    renderPage();
    const note = await screen.findByTestId('courses-cap');
    expect(note.textContent).toContain('812');
  });

  it('a 403 on publish shows the permission message', async () => {
    api.post.mockRejectedValue({ response: { status: 403, data: {} } });
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: 'Publish: Draft course' }));
    await waitFor(() => expect(toast.error).toHaveBeenCalledWith('You need the course edit permission.'));
  });

  it('in Arabic the page shows Arabic text, no raw keys, and the back arrow is flipped', async () => {
    lang.current = 'ar';
    renderPage();
    expect(await screen.findByRole('button', { name: 'نشر: Draft course' })).toBeTruthy();
    expect(screen.getByRole('heading', { name: 'إدارة الدورات' })).toBeTruthy();
    expect(document.body.textContent).not.toContain('adminCourses.');
    expect(document.querySelector('button svg.-scale-x-100')).not.toBeNull();
  });

  it('an archived course shows an Archived badge and no publish button', async () => {
    api.get.mockImplementation((url: string) =>
      Promise.resolve({ data: url === '/admin/courses/' ? { count: 1, results: [{ ...draft, status: 'archived' }] } : [] }));
    renderPage();
    expect(await screen.findByText('Archived')).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Publish: Draft course' })).toBeNull();
  });
});
