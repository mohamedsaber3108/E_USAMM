import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import AdminAIControl from './AdminAIControl';
import { aiControlApi } from '@/api';

let mockUser: { is_staff: boolean; is_superuser: boolean } | null = null;
let mockLang = 'en';

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: mockUser, isLoading: false }),
}));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => key,
    i18n: { language: mockLang },
  }),
}));

vi.mock('@/components/SEO', () => ({ default: () => null }));

vi.mock('@/api', () => ({
  aiControlApi: {
    credentials: vi.fn(),
    createCredential: vi.fn(),
    rotateCredential: vi.fn(),
    testCredential: vi.fn(),
    saveRoute: vi.fn(),
  },
}));

const cred = {
  id: 7,
  provider: 'openai',
  label: 'main',
  region: '',
  fingerprint: 'ab12cd34',
  version: 1,
  is_active: true,
  last_tested_at: null,
  last_test_ok: null,
};

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={['/admin/ai-control']}>
        <Routes>
          <Route path="/admin/ai-control" element={<AdminAIControl />} />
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

describe('AdminAIControl', () => {
  beforeEach(() => {
    mockUser = { is_staff: true, is_superuser: true };
    mockLang = 'en';
    Object.values(aiControlApi).forEach((f) => vi.mocked(f).mockReset());
  });

  it('has the same keys in en and ar', () => {
    const e = keysDeep((en as Record<string, Record<string, unknown>>).adminAIControl).sort();
    const a = keysDeep((ar as Record<string, Record<string, unknown>>).adminAIControl).sort();
    expect(a).toEqual(e);
  });

  it('renders the credential list with the fingerprint only', async () => {
    vi.mocked(aiControlApi.credentials).mockResolvedValue({ data: { results: [cred] } } as never);
    renderPage();
    const card = await screen.findByTestId('cred-7');
    expect(card.textContent).toContain('openai');
    expect(card.textContent).toContain('main');
    expect(card.textContent).toContain('ab12cd34');
  });

  it('shows the empty state', async () => {
    vi.mocked(aiControlApi.credentials).mockResolvedValue({ data: { results: [] } } as never);
    renderPage();
    expect(await screen.findByTestId('aic-empty')).toBeDefined();
  });

  it('shows an error when the list call fails', async () => {
    vi.mocked(aiControlApi.credentials).mockRejectedValue(new Error('boom'));
    renderPage();
    expect(await screen.findByText('adminAIControl.loadFailed')).toBeDefined();
  });

  it('renders no secret input or secret value until a form is opened', async () => {
    vi.mocked(aiControlApi.credentials).mockResolvedValue({
      data: { results: [{ ...cred, secret: 'sk-LEAK-123', encrypted_secret: 'gAAAA-LEAK' }] },
    } as never);
    const { container } = renderPage();
    await screen.findByTestId('cred-7');
    expect(container.querySelector('input[type="password"]')).toBeNull();
    expect(container.innerHTML).not.toContain('LEAK');
  });

  it('shows the API error text when a test is refused', async () => {
    vi.mocked(aiControlApi.credentials).mockResolvedValue({ data: { results: [cred] } } as never);
    vi.mocked(aiControlApi.testCredential).mockRejectedValue({
      response: { status: 403, data: { detail: 'Recent MFA check required.' } },
    });
    renderPage();
    await screen.findByTestId('cred-7');
    fireEvent.change(screen.getByLabelText('adminAIControl.reasonLabel'), { target: { value: 'check' } });
    fireEvent.click(screen.getByText('adminAIControl.test'));
    const alert = await screen.findByRole('alert');
    expect(alert.textContent).toContain('Recent MFA check required.');
    expect(aiControlApi.testCredential).toHaveBeenCalledWith(7, 'check');
  });

  it('needs a reason before it calls a write', async () => {
    vi.mocked(aiControlApi.credentials).mockResolvedValue({ data: { results: [cred] } } as never);
    renderPage();
    await screen.findByTestId('cred-7');
    fireEvent.click(screen.getByText('adminAIControl.test'));
    expect(screen.getByText('adminAIControl.reasonRequired')).toBeDefined();
    expect(aiControlApi.testCredential).not.toHaveBeenCalled();
  });

  it('saves a route from the routes tab and shows the warning', async () => {
    vi.mocked(aiControlApi.credentials).mockResolvedValue({ data: { results: [] } } as never);
    vi.mocked(aiControlApi.saveRoute).mockResolvedValue({
      data: { id: 1, task: 'course_generation', provider: 'bedrock', model_id: 'm1', fallback: [], enabled: true, warning: 'not checked' },
    } as never);
    renderPage();
    fireEvent.click(screen.getByRole('tab', { name: 'adminAIControl.tabs.routes' }));
    fireEvent.change(screen.getByLabelText('adminAIControl.modelId'), { target: { value: ' m1 ' } });
    fireEvent.change(screen.getAllByLabelText('adminAIControl.reasonLabel')[0], { target: { value: 'why' } });
    fireEvent.click(screen.getByText('adminAIControl.routeSave'));
    await waitFor(() =>
      expect(aiControlApi.saveRoute).toHaveBeenCalledWith({
        task: 'course_generation', provider: 'bedrock', model_id: 'm1', fallback: [], enabled: true, reason: 'why',
      }),
    );
    expect(await screen.findByText('not checked')).toBeDefined();
  });

  it('shows the static status note', async () => {
    vi.mocked(aiControlApi.credentials).mockResolvedValue({ data: { results: [] } } as never);
    renderPage();
    fireEvent.click(screen.getByRole('tab', { name: 'adminAIControl.tabs.status' }));
    expect(screen.getByText('adminAIControl.statusNote')).toBeDefined();
  });

  it('renders right to left in Arabic', async () => {
    mockLang = 'ar';
    vi.mocked(aiControlApi.credentials).mockResolvedValue({ data: { results: [cred] } } as never);
    renderPage();
    await screen.findByTestId('cred-7');
    expect(screen.getByTestId('aic-root').getAttribute('dir')).toBe('rtl');
  });

  it('sends a non-staff user home and makes no call', () => {
    mockUser = { is_staff: false, is_superuser: false };
    renderPage();
    expect(screen.getByTestId('home')).toBeDefined();
    expect(aiControlApi.credentials).not.toHaveBeenCalled();
  });
});
