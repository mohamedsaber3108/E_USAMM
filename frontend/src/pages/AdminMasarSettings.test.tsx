import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import client from '@/api/client';
import AdminMasarSettings from './AdminMasarSettings';
import { ADMIN_NAV_GROUPS } from '@/admin/design/navConfig';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';

let lang = 'en';

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: lang } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }));
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { is_staff: true, is_superuser: false }, isLoading: false }),
}));
vi.mock('@/api/client', () => ({ default: { get: vi.fn(), patch: vi.fn() } }));

const get = client.get as unknown as ReturnType<typeof vi.fn>;
const patch = client.patch as unknown as ReturnType<typeof vi.fn>;

const row = {
  cohort_id: 7, cohort_name: 'Spring', cohort_status: 'running', program_id: 1,
  program_title_en: 'Marketing Diploma', program_title_ar: 'دبلوم التسويق', configured: false,
  masar_enabled: true, guide_enabled: true, tutor_enabled: true, coach_enabled: true,
  proactive_nudges: true, staff_assistant_enabled: false, tutor_max_hint_level: 3, daily_message_cap: null,
};

function show() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <AdminMasarSettings />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  lang = 'en';
  get.mockReset();
  patch.mockReset();
  get.mockResolvedValue({ data: { count: 1, results: [row] } });
  patch.mockResolvedValue({ data: row });
});

describe('AdminMasarSettings', () => {
  it('lists cohorts with default values and saves a change as a PATCH', async () => {
    show();
    fireEvent.click(await screen.findByText(/Marketing Diploma \/ Spring/));
    fireEvent.click(screen.getByLabelText('Tutor role'));
    fireEvent.change(screen.getByLabelText(/Daily message cap/), { target: { value: '25' } });
    fireEvent.click(screen.getByText('Save'));
    await waitFor(() => expect(patch).toHaveBeenCalledTimes(1));
    const [url, body] = patch.mock.calls[0];
    expect(url).toBe('/programs/admin/masar-settings/7/');
    expect(body).toMatchObject({ tutor_enabled: false, daily_message_cap: 25, masar_enabled: true, tutor_max_hint_level: 3 });
  });

  it('blocks a cap outside 1 to 1000', async () => {
    show();
    fireEvent.click(await screen.findByText(/Marketing Diploma \/ Spring/));
    fireEvent.change(screen.getByLabelText(/Daily message cap/), { target: { value: '5000' } });
    expect(screen.getByRole('alert')).toBeTruthy();
    expect((screen.getByText('Save') as HTMLButtonElement).disabled).toBe(true);
  });

  it('shows Arabic text and right-to-left direction', async () => {
    lang = 'ar';
    const { container } = show();
    expect(await screen.findByText(/دبلوم التسويق \/ Spring/)).toBeTruthy();
    expect(container.firstElementChild?.getAttribute('dir')).toBe('rtl');
  });

  it('says so when cohorts are off (404)', async () => {
    get.mockReset();
    get.mockRejectedValue({ response: { status: 404 } });
    show();
    expect(await screen.findByText('Cohorts are not turned on yet.')).toBeTruthy();
  });

  it('has a sidebar entry with labels in both languages', () => {
    const items = ADMIN_NAV_GROUPS.flatMap((g) => g.items);
    const item = items.find((i) => i.path === '/admin/programs/masar');
    expect(item).toBeTruthy();
    const e = (en as { adminNav: { items: Record<string, string> } }).adminNav.items;
    const a = (ar as { adminNav: { items: Record<string, string> } }).adminNav.items;
    expect(e[item!.labelKey]).toBeTruthy();
    expect(a[item!.labelKey]).toBeTruthy();
  });
});
