import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import AdminPracticeTemplates from './AdminPracticeTemplates';
import client from '@/api/client';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';

let lang = 'en';
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { is_staff: true, is_superuser: false }, isLoading: false, isAuthenticated: true }),
}));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: lang } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }));
vi.mock('@/api/client', () => ({ default: { get: vi.fn(), post: vi.fn() } }));

const api = client as unknown as { get: ReturnType<typeof vi.fn>; post: ReturnType<typeof vi.fn> };

const row = {
  id: 7, code: 'pilot-js-num-remainder', family: 'numeric_calc', title: 'Remainder', title_ar: 'الباقي',
  status: 'review', version: 1, validation: null,
};
let detail: Record<string, unknown>;

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <AdminPracticeTemplates />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  lang = 'en';
  detail = { ...row, stem: 'What is {a} mod {b}?', stem_ar: 'ما هو الباقي؟', answer_spec: {}, validation_report: {} };
  api.get.mockImplementation((url: string) => {
    if (url === '/practice/admin/templates/') return Promise.resolve({ data: { count: 1, results: [row] } });
    if (url === '/practice/admin/templates/7/') return Promise.resolve({ data: detail });
    if (url === '/practice/admin/templates/7/preview/') {
      return Promise.resolve({ data: { seeds: [{ seed: 1, stem: 'What is 7 mod 3?', stem_ar: '', answer_key: { value: '1' } }] } });
    }
    return Promise.resolve({ data: {} });
  });
  api.post.mockResolvedValue({ data: {} });
});

async function open() {
  renderPage();
  fireEvent.click(await screen.findByRole('button', { name: 'pilot-js-num-remainder' }));
  await screen.findByText('What is {a} mod {b}?');
}

describe('AdminPracticeTemplates', () => {
  it('lists templates from the staff API', async () => {
    renderPage();
    expect(await screen.findByText('pilot-js-num-remainder')).toBeTruthy();
    expect(api.get).toHaveBeenCalledWith('/practice/admin/templates/');
  });

  it('preview calls the API and shows the key', async () => {
    await open();
    fireEvent.click(screen.getByRole('button', { name: 'Preview 5 seeds' }));
    await waitFor(() => expect(api.get).toHaveBeenCalledWith('/practice/admin/templates/7/preview/', { params: { n: 5 } }));
    expect((await screen.findByTestId('seeds')).textContent).toContain('What is 7 mod 3?');
    expect(screen.getByTestId('seeds').textContent).toContain('"value":"1"');
  });

  it('publish is disabled while there is no passing report', async () => {
    await open();
    expect((screen.getByRole('button', { name: 'Publish' }) as HTMLButtonElement).disabled).toBe(true);
    expect(screen.getByRole('status').textContent).toContain('passing validator report');
  });

  it('publish is disabled when the report fails and shows the failures', async () => {
    detail.validation_report = { passed: false, seeds: 50, failures: ['mutants_fail: seed 1'] };
    await open();
    expect((screen.getByRole('button', { name: 'Publish' }) as HTMLButtonElement).disabled).toBe(true);
    expect(screen.getByTestId('report').textContent).toContain('mutants_fail: seed 1');
  });

  it('publish is enabled for a passing report and posts to the publish endpoint', async () => {
    detail.validation_report = { passed: true, seeds: 50, failures: [] };
    await open();
    const btn = screen.getByRole('button', { name: 'Publish' }) as HTMLButtonElement;
    expect(btn.disabled).toBe(false);
    fireEvent.click(btn);
    await waitFor(() => expect(api.post).toHaveBeenCalledWith('/practice/admin/templates/7/publish/'));
  });

  it('run validator posts to the validate endpoint', async () => {
    await open();
    fireEvent.click(screen.getByRole('button', { name: 'Run validator' }));
    await waitFor(() => expect(api.post).toHaveBeenCalledWith('/practice/admin/templates/7/validate/'));
  });

  it('renders right to left in Arabic', async () => {
    lang = 'ar';
    renderPage();
    await screen.findByText('pilot-js-num-remainder');
    expect(document.querySelector('div[dir="rtl"]')).toBeTruthy();
    expect(screen.getByRole('heading', { level: 1 }).textContent).toBe('قوالب التدريب');
  });

  it('has the nav label in English and Arabic', () => {
    const e = (en.adminNav as unknown as { items: Record<string, string> }).items;
    const a = (ar.adminNav as unknown as { items: Record<string, string> }).items;
    expect(e.practiceTemplates).toBeTruthy();
    expect(a.practiceTemplates).toBeTruthy();
  });
});
