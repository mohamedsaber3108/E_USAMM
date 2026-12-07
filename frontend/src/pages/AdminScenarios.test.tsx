import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import AdminScenarios from './AdminScenarios';
import AdminPrograms from './AdminPrograms';
import client from '@/api/client';

let isSuper = false;
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { is_staff: true, is_superuser: isSuper }, isLoading: false, isAuthenticated: true }),
}));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: 'en' } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }));
vi.mock('@/api/client', () => ({ default: { get: vi.fn(), post: vi.fn(), patch: vi.fn() } }));

const api = client as unknown as Record<'get' | 'post' | 'patch', ReturnType<typeof vi.fn>>;

function wrap(ui: JSX.Element) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  isSuper = false;
  api.get.mockImplementation((url: string) => {
    if (url === '/simulations/admin/scenarios/') {
      return Promise.resolve({
        data: {
          count: 1,
          results: [{
            scenario: 'marketing_budget_v2', status: 'draft',
            presentations: [{ id: 5, locale: 'en', status: 'draft', title: 'Budget', role: 'Lead', context: '' }],
            advisors: [{ key: 'cfo', name_en: 'CFO', name_ar: 'المالي' }],
          }],
        },
      });
    }
    if (url === '/programs/admin/programs/') {
      return Promise.resolve({ data: { count: 1, results: [{ id: 3, slug: 'p', title_en: 'Diploma', title_ar: '', status: 'draft', item_count: 2 }] } });
    }
    return Promise.resolve({ data: {} });
  });
  api.post.mockResolvedValue({ data: {} });
});

describe('AdminScenarios', () => {
  it('lists scenarios and hides Publish from plain staff', async () => {
    wrap(<AdminScenarios />);
    expect(await screen.findByText('marketing_budget_v2')).toBeTruthy();
    expect(screen.getByText('CFO')).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Publish' })).toBeNull();
  });

  it('superuser publish posts the draft ids', async () => {
    isSuper = true;
    wrap(<AdminScenarios />);
    fireEvent.click(await screen.findByRole('button', { name: 'Publish' }));
    await vi.waitFor(() =>
      expect(api.post).toHaveBeenCalledWith('/simulations/admin/scenarios/publish/', { ids: [5] }),
    );
  });
});

describe('AdminPrograms', () => {
  it('lists programs and creates a draft', async () => {
    wrap(<AdminPrograms />);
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
});
