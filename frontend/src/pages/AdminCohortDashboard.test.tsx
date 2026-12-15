import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import client from '@/api/client';
import AdminCohortDashboard from './AdminCohortDashboard';
import { ADMIN_NAV_GROUPS } from '@/admin/design/navConfig';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';

let lang = 'en';

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: lang } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/api/client', () => ({ default: { get: vi.fn() } }));

const get = client.get as unknown as ReturnType<typeof vi.fn>;

const cohort = {
  id: 7, name: 'Spring', status: 'running', program: 9, program_title_en: 'Marketing Diploma',
  program_title_ar: 'دبلوم التسويق', learners: 12, at_risk: 2, open_tasks: 2,
};
const dash = {
  funnel: [{ key: 'enrolled', count: 12, label_en: 'Enrolled', label_ar: 'مسجّل' }],
  states: [{ key: 'active', count: 9, label_en: 'Active', label_ar: 'نشط' }],
  progress: [{ from: 0, to: 0, count: 3 }],
  attendance: [{ session: 1, title_en: 'Intro', title_ar: 'مقدمة', present: 8, absent: 1, excused: 1, unmarked: 2, rate: 67 }],
  at_risk: { open: 1, results: [{ task: 4, user: 31, reason_en: 'No activity for two weeks', reason_ar: 'لا يوجد نشاط منذ أسبوعين' }] },
  materials: { published: 2, internal: 1 },
};

function show() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <AdminCohortDashboard />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  lang = 'en';
  get.mockReset();
  get.mockImplementation((url: string) =>
    Promise.resolve({ data: url.includes('instructor') ? { count: 1, results: [cohort] } : dash }),
  );
});

describe('AdminCohortDashboard', () => {
  it('links each cohort to its admin page', async () => {
    show();
    const link = await screen.findByText('b3.openCohort');
    expect(link.getAttribute('href')).toBe('/admin/programs/9/cohorts/7');
  });

  it('lists the cohorts and shows the dashboard of the one picked, with learner ids only', async () => {
    show();
    fireEvent.click(await screen.findByText(/Marketing Diploma \/ Spring/));
    expect(await screen.findByText('Intro')).toBeTruthy();
    expect(screen.getByText(/Learner #31/)).toBeTruthy();
    expect(get).toHaveBeenCalledWith('/programs/admin/cohorts/7/dashboard/');
  });

  it('shows Arabic text and right-to-left direction', async () => {
    lang = 'ar';
    const { container } = show();
    fireEvent.click(await screen.findByText(/دبلوم التسويق \/ Spring/));
    expect(await screen.findByText('مقدمة')).toBeTruthy();
    expect(container.firstElementChild?.getAttribute('dir')).toBe('rtl');
  });

  it('says so when the flag is off (404) and when the user is not staff (403)', async () => {
    get.mockReset();
    get.mockRejectedValue({ response: { status: 404 } });
    const first = show();
    expect(await screen.findByText('The cohort dashboard is not turned on yet.')).toBeTruthy();
    first.unmount();
    get.mockReset();
    get.mockRejectedValue({ response: { status: 403 } });
    show();
    expect(await screen.findByText('This page is for staff and instructors.')).toBeTruthy();
  });

  it('has a sidebar entry with labels in both languages', () => {
    const item = ADMIN_NAV_GROUPS.flatMap((g) => g.items).find((i) => i.path === '/admin/programs/cohorts');
    expect(item).toBeTruthy();
    const e = (en as { adminNav: { items: Record<string, string> } }).adminNav.items;
    const a = (ar as { adminNav: { items: Record<string, string> } }).adminNav.items;
    expect(e[item!.labelKey]).toBeTruthy();
    expect(a[item!.labelKey]).toBeTruthy();
  });
});
