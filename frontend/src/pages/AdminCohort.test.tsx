import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import client from '@/api/client';
import { AdminRoute } from '@/components/ProtectedRoute';
import AdminCohort from './AdminCohort';
import appSource from '@/App.tsx?raw';
import enB3 from '@/i18n/modules/b3.en.json';
import arB3 from '@/i18n/modules/b3.ar.json';

let lang = 'en';
let auth: { user: { is_staff: boolean; is_superuser: boolean } | null; isAuthenticated: boolean; isLoading: boolean } = {
  user: { is_staff: true, is_superuser: false }, isAuthenticated: true, isLoading: false,
};

function lookup(tree: unknown, key: string): string | undefined {
  let node = tree as Record<string, unknown> | string | undefined;
  for (const part of key.split('.')) {
    if (!node || typeof node !== 'object') return undefined;
    node = (node as Record<string, unknown>)[part] as typeof node;
  }
  return typeof node === 'string' ? node : undefined;
}

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    // Real side-file text, so a missing key shows up as the raw key in these tests.
    t: (k: string, o?: Record<string, string>) => {
      const s = lookup((lang === 'ar' ? arB3 : enB3).b3, k.replace(/^b3\./, '')) ?? k;
      return s.replace(/\{\{(\w+)\}\}/g, (_m, name: string) => String(o?.[name] ?? ''));
    },
    i18n: { language: lang, dir: () => (lang === 'ar' ? 'rtl' : 'ltr') },
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/components/LoadingSpinner', () => ({ default: () => <p>spinner</p> }));
vi.mock('@/contexts/AuthContext', () => ({ useAuth: () => auth }));
vi.mock('@/api/client', () => ({ default: { get: vi.fn() } }));

const get = client.get as unknown as ReturnType<typeof vi.fn>;

const cohortRow = {
  id: 7, name: 'Spring', status: 'running', program: 3, program_title_en: 'Marketing Diploma',
  program_title_ar: 'دبلوم التسويق', starts_on: '2026-03-01', ends_on: null,
};
const dash = {
  funnel: [{ key: 'enrolled', count: 12, label_en: 'Enrolled', label_ar: 'مسجّل' }],
  states: [{ key: 'active', count: 9, label_en: 'Active', label_ar: 'نشط' }],
  progress: [{ from: 0, to: 0, count: 3 }],
  attendance: [{ session: 1, title_en: 'Intro', title_ar: 'مقدمة', present: 8, absent: 1, excused: 1, unmarked: 2, rate: 67 }],
  at_risk: { open: 1, results: [{ task: 4, user: 31, reason_en: 'No activity', reason_ar: 'لا يوجد نشاط' }] },
};
const data: Record<string, unknown> = {
  dashboard: dash,
  roster: {
    count: 1, capacity: 20, seats_taken: 1,
    results: [{ user_id: 5, email: 'sara@example.com', name: 'Sara Ali', role: 'learner', status: 'active', progress: 40 }],
  },
  sessions: { results: [{ id: 1, title_en: 'Kickoff', title_ar: 'الانطلاق', starts_at: '2026-03-02T10:00:00Z', mode: 'online', is_published: true, is_cancelled: false }] },
  materials: { results: [{ id: 2, kind: 'card_lesson', title_en: 'Week one', title_ar: 'الأسبوع الأول', visibility: 'published' }] },
  assignments: { results: [{ id: 3, title_en: 'Brief', title_ar: 'الملخص', due_at: '2026-03-10T10:00:00Z', max_points: 100, visibility: 'published' }] },
  automations: { results: [{ key: 'welcome', enabled: true, send_mode: 'draft', effective_mode: 'draft' }] },
};

function show(path = '/admin/programs/3/cohorts/7') {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/admin/programs/:id/cohorts/:cid" element={<AdminRoute><AdminCohort /></AdminRoute>} />
          <Route path="/login" element={<p>login page</p>} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

function serve(over: Record<string, unknown> = {}) {
  get.mockImplementation((url: string) => {
    if (url.includes('instructor')) return Promise.resolve({ data: { count: 1, results: [cohortRow] } });
    const key = url.replace(/^\/programs\/admin\/cohorts\/7\//, '').replace(/\/$/, '');
    const body = key in over ? over[key] : data[key];
    return body instanceof Error ? Promise.reject(body) : Promise.resolve({ data: body });
  });
}

beforeEach(() => {
  lang = 'en';
  auth = { user: { is_staff: true, is_superuser: false }, isAuthenticated: true, isLoading: false };
  get.mockReset();
  serve();
});

const TAB_IDS = ['overview', 'roster', 'sessions', 'materials', 'assignments', 'communications', 'tracking', 'certificates', 'settings'];
const EN_TABS = ['Overview', 'Roster', 'Sessions', 'Materials', 'Assignments', 'Communications', 'Tracking', 'Certificates', 'Settings'];
const AR_TABS = (arB3.b3.tabs as Record<string, string>);

describe('AdminCohort tabs', () => {
  it('shows the nine tabs in English and selects Overview first', async () => {
    show();
    const tabs = within(await screen.findByRole('tablist')).getAllByRole('tab');
    expect(tabs.map((t) => t.textContent)).toEqual(EN_TABS);
    expect(tabs[0].getAttribute('aria-selected')).toBe('true');
    expect(await screen.findByText('Enrolled')).toBeTruthy();
    expect(await screen.findByText('Cohort: Spring')).toBeTruthy();
  });

  it('shows the nine tabs in Arabic with right-to-left arrows moving to the next tab', async () => {
    lang = 'ar';
    show();
    const tabs = within(await screen.findByRole('tablist')).getAllByRole('tab');
    expect(tabs.map((t) => t.textContent)).toEqual(TAB_IDS.map((id) => AR_TABS[id]));
    fireEvent.keyDown(tabs[0], { key: 'ArrowLeft' });
    expect(screen.getAllByRole('tab')[1].getAttribute('aria-selected')).toBe('true');
    expect(await screen.findByText('Sara Ali')).toBeTruthy();
  });

  const SHOWS: [string, string, string][] = [
    ['roster', 'Sara Ali', 'Sara Ali'],
    ['sessions', 'Kickoff', 'الانطلاق'],
    ['materials', 'Week one', 'الأسبوع الأول'],
    ['assignments', 'Brief', 'الملخص'],
    ['tracking', 'Intro', 'مقدمة'],
    ['settings', 'welcome', 'welcome'],
  ];
  for (const lng of ['en', 'ar']) {
    for (const [id, en, ar] of SHOWS) {
      it(`${id} tab shows real data in ${lng}`, async () => {
        lang = lng;
        show();
        fireEvent.click(await screen.findByRole('tab', { name: (lng === 'ar' ? AR_TABS : Object.fromEntries(TAB_IDS.map((k, i) => [k, EN_TABS[i]])))[id] }));
        expect(await screen.findByText(lng === 'ar' ? ar : en)).toBeTruthy();
      });
    }
  }

  it('tracking lists at-risk learners by id only', async () => {
    show();
    fireEvent.click(await screen.findByRole('tab', { name: 'Tracking' }));
    expect(await screen.findByText(/Learner 31: No activity/)).toBeTruthy();
  });

  it('communications and certificates show a plain empty state with no button inside the panel', async () => {
    show();
    for (const [name, text] of [['Communications', /No cohort messages/], ['Certificates', /No certificate data/]] as const) {
      fireEvent.click(await screen.findByRole('tab', { name }));
      expect(await screen.findByText(text)).toBeTruthy();
      expect(within(screen.getByRole('tabpanel')).queryAllByRole('button')).toHaveLength(0);
    }
  });

  it('shows the empty state in Arabic for a tab with no rows', async () => {
    lang = 'ar';
    serve({ sessions: { results: [] } });
    show();
    fireEvent.click(await screen.findByRole('tab', { name: AR_TABS.sessions }));
    expect(await screen.findByText(arB3.b3.state.empty)).toBeTruthy();
  });

  it('says so when a section is off (404), forbidden (403) or fails', async () => {
    const fail = (status: number) => Object.assign(new Error('x'), { response: { status } });
    serve({ roster: fail(404), sessions: fail(403), materials: fail(500) });
    show();
    fireEvent.click(await screen.findByRole('tab', { name: 'Roster' }));
    expect(await screen.findByText(enB3.b3.state.off)).toBeTruthy();
    fireEvent.click(screen.getByRole('tab', { name: 'Sessions' }));
    expect(await screen.findByText(enB3.b3.state.forbidden)).toBeTruthy();
    fireEvent.click(screen.getByRole('tab', { name: 'Materials' }));
    expect(await screen.findByText(enB3.b3.state.error)).toBeTruthy();
  });
});

describe('AdminCohort route guard', () => {
  it('sends an anonymous visitor to login', async () => {
    auth = { user: null, isAuthenticated: false, isLoading: false };
    show();
    expect(await screen.findByText('login page')).toBeTruthy();
    expect(get).not.toHaveBeenCalled();
  });

  it('keeps a signed-in learner out and loads nothing', () => {
    auth = { user: { is_staff: false, is_superuser: false }, isAuthenticated: true, isLoading: false };
    show();
    expect(screen.queryByRole('tablist')).toBeNull();
    expect(get).not.toHaveBeenCalled();
  });

  it('wraps the route in AdminRoute, not ProtectedRoute', () => {
    const line = appSource.split('\n').find((l) => l.includes('/admin/programs/:id/cohorts/:cid')) ?? '';
    expect(line).toContain('<AdminRoute><AdminCohort />');
    expect(line).not.toContain('ProtectedRoute');
  });
});
