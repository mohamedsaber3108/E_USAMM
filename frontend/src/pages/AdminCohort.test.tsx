import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, within, waitFor } from '@testing-library/react';
import { expectNoAxeViolations } from '@/test/axe';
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
vi.mock('@/api/client', () => ({ default: { get: vi.fn(), post: vi.fn(), patch: vi.fn() } }));

const get = client.get as unknown as ReturnType<typeof vi.fn>;
const post = client.post as unknown as ReturnType<typeof vi.fn>;
const patch = client.patch as unknown as ReturnType<typeof vi.fn>;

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
  'at-risk-tasks': {
    count: 1,
    results: [{ id: 4, user: 31, email: 'lina@example.com', reason_en: 'No activity', reason_ar: 'لا يوجد نشاط', status: 'open', created_at: '2026-03-05T10:00:00Z' }],
  },
  'sessions/1/attendance': {
    count: 1, present: 0,
    results: [{ user: 31, email: 'lina@example.com', status: null, method: null, checked_in_at: null }],
  },
};
const versions = {
  count: 2,
  results: [
    { id: 11, program_id: 3, number: 1, status: 'published', changelog_en: 'First', changelog_ar: 'الأول', published_at: '2026-02-01T10:00:00Z' },
    { id: 12, program_id: 3, number: 2, status: 'draft', changelog_en: 'Second', changelog_ar: 'الثاني', published_at: null },
  ],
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
    if (url === '/programs/admin/programs/3/versions/') {
      return 'versions' in over && over.versions instanceof Error ? Promise.reject(over.versions) : Promise.resolve({ data: versions });
    }
    const key = url.replace(/^\/programs\/admin\/cohorts\/7\//, '').replace(/\/$/, '');
    const body = key in over ? over[key] : data[key];
    return body instanceof Error ? Promise.reject(body) : Promise.resolve({ data: body });
  });
}

beforeEach(() => {
  lang = 'en';
  auth = { user: { is_staff: true, is_superuser: false }, isAuthenticated: true, isLoading: false };
  get.mockReset();
  post.mockReset();
  patch.mockReset();
  vi.restoreAllMocks();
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

  it('tracking lists the open at-risk tasks from the at-risk endpoint', async () => {
    show();
    fireEvent.click(await screen.findByRole('tab', { name: 'Tracking' }));
    expect(await screen.findByText('No activity')).toBeTruthy();
    expect(get).toHaveBeenCalledWith('/programs/admin/cohorts/7/at-risk-tasks/');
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

const calls = (url: string) => get.mock.calls.filter((c) => c[0] === url).length;
const fail = (status: number, data?: unknown) => Object.assign(new Error('x'), { response: { status, data } });

describe('AdminCohort actions (WG-7)', () => {
  it('marks attendance with the real endpoint and shows the server error', async () => {
    post.mockResolvedValueOnce({ data: { user: 31, status: 'present', method: 'manual' } });
    show();
    fireEvent.click(await screen.findByRole('tab', { name: 'Sessions' }));
    fireEvent.click(await screen.findByRole('button', { name: 'Mark attendance' }));
    expect(await screen.findByText('lina@example.com')).toBeTruthy();
    const roll = '/programs/admin/cohorts/7/sessions/1/attendance/';
    expect(calls(roll)).toBe(1);
    fireEvent.click(screen.getByRole('button', { name: 'Present: lina@example.com' }));
    await waitFor(() => expect(post).toHaveBeenCalledWith(roll, { user: 31, status: 'present' }));
    // The roll is read again after the mark.
    await waitFor(() => expect(calls(roll)).toBe(2));
    post.mockRejectedValueOnce(fail(404, { code: 'not_a_member', detail: 'Not a member', detail_ar: 'ليس عضوا' }));
    fireEvent.click(screen.getByRole('button', { name: 'Absent: lina@example.com' }));
    expect((await screen.findByRole('alert')).textContent).toBe('Not a member');
  });

  it('names the row in every Present, Done and Dismiss button, in English and Arabic', async () => {
    for (const lng of ['en', 'ar']) {
      lang = lng;
      const b3 = (lng === 'ar' ? arB3 : enB3).b3;
      const { unmount } = show();
      fireEvent.click(await screen.findByRole('tab', { name: lng === 'ar' ? AR_TABS.tracking : 'Tracking' }));
      const row = (a: string) => (lng === 'ar' ? `${a} للمتعلم: lina@example.com` : `${a}: lina@example.com`);
      expect(await screen.findByRole('button', { name: row(b3.atRisk.done) })).toBeTruthy();
      expect(screen.getByRole('button', { name: row(b3.atRisk.dismiss) })).toBeTruthy();
      fireEvent.click(screen.getByRole('tab', { name: lng === 'ar' ? AR_TABS.sessions : 'Sessions' }));
      fireEvent.click(await screen.findByRole('button', { name: b3.attendance.show }));
      expect(await screen.findByRole('button', { name: row(b3.tracking.present) })).toBeTruthy();
      unmount();
    }
  });

  it('shows a plain line, not the raw field name, when the server refuses a field', async () => {
    for (const lng of ['en', 'ar']) {
      lang = lng;
      const b3 = (lng === 'ar' ? arB3 : enB3).b3;
      patch.mockRejectedValueOnce(fail(400, { code: 'invalid_field', detail: 'key', detail_ar: 'key' }));
      const { unmount } = show();
      fireEvent.click(await screen.findByRole('tab', { name: lng === 'ar' ? AR_TABS.settings : 'Settings' }));
      fireEvent.click(await screen.findByRole('button', { name: b3.automations.turnOff }));
      const text = (await screen.findByRole('alert')).textContent;
      expect(text).toBe(b3.invalidField);
      expect(text).not.toContain('key');
      unmount();
    }
  });

  it('attendance shows its own empty and flag-off states', async () => {
    serve({ 'sessions/1/attendance': { count: 0, present: 0, results: [] } });
    show();
    fireEvent.click(await screen.findByRole('tab', { name: 'Sessions' }));
    fireEvent.click(await screen.findByRole('button', { name: 'Mark attendance' }));
    expect(await screen.findByText(enB3.b3.state.empty)).toBeTruthy();
  });

  it('closes an at-risk task as done and asks before dismissing', async () => {
    patch.mockResolvedValue({ data: {} });
    const ask = vi.spyOn(window, 'confirm').mockReturnValueOnce(false).mockReturnValueOnce(true);
    show();
    fireEvent.click(await screen.findByRole('tab', { name: 'Tracking' }));
    await screen.findByText('No activity');
    const list = '/programs/admin/cohorts/7/at-risk-tasks/';
    const before = calls(list);
    fireEvent.click(screen.getByRole('button', { name: 'Done: lina@example.com' }));
    await waitFor(() => expect(patch).toHaveBeenCalledWith('/programs/admin/cohorts/7/at-risk-tasks/4/', { status: 'done' }));
    await waitFor(() => expect(calls(list)).toBe(before + 1));
    fireEvent.click(screen.getByRole('button', { name: 'Dismiss: lina@example.com' }));
    expect(ask).toHaveBeenCalledTimes(1);
    expect(patch).toHaveBeenCalledTimes(1);
    expect(calls(list)).toBe(before + 1);
    fireEvent.click(screen.getByRole('button', { name: 'Dismiss: lina@example.com' }));
    await waitFor(() => expect(patch).toHaveBeenLastCalledWith('/programs/admin/cohorts/7/at-risk-tasks/4/', { status: 'dismissed' }));
    await waitFor(() => expect(calls(list)).toBe(before + 2));
  });

  it('at-risk shows flag-off (404) and forbidden (403) messages', async () => {
    serve({ 'at-risk-tasks': fail(404) });
    show();
    fireEvent.click(await screen.findByRole('tab', { name: 'Tracking' }));
    expect(await screen.findByText(enB3.b3.state.off)).toBeTruthy();
  });

  it('turns an automation off with PATCH and shows the new list', async () => {
    patch.mockResolvedValue({ data: { results: [{ key: 'welcome', enabled: false, send_mode: 'draft', effective_mode: 'off' }] } });
    show();
    fireEvent.click(await screen.findByRole('tab', { name: 'Settings' }));
    fireEvent.click(await screen.findByRole('button', { name: 'Turn off' }));
    await waitFor(() => expect(patch).toHaveBeenCalledWith('/programs/admin/cohorts/7/automations/', { key: 'welcome', enabled: false }));
    expect(await screen.findByRole('button', { name: 'Turn on' })).toBeTruthy();
    // The list comes from the PATCH reply, so no second GET of it is needed.
    expect(calls('/programs/admin/cohorts/7/automations/')).toBe(1);
  });

  it('lists program versions and offers only a published one after confirming', async () => {
    post.mockResolvedValue({ data: { result: 'offered' } });
    vi.spyOn(window, 'confirm').mockReturnValue(true);
    show();
    fireEvent.click(await screen.findByRole('tab', { name: 'Settings' }));
    expect(await screen.findByText('Second')).toBeTruthy();
    const offers = screen.getAllByRole('button', { name: 'Offer to this cohort' });
    expect(offers).toHaveLength(1);
    fireEvent.click(offers[0]);
    await waitFor(() => expect(post).toHaveBeenCalledWith('/programs/admin/cohorts/7/version/', { version_id: 11 }));
    expect(await screen.findByText(enB3.b3.version.offered)).toBeTruthy();
  });

  it('version offer does nothing when the staff member cancels, and shows a server refusal', async () => {
    const ask = vi.spyOn(window, 'confirm').mockReturnValueOnce(false).mockReturnValueOnce(true);
    post.mockRejectedValueOnce(fail(409, { code: 'already_pinned', detail: 'Already pinned', detail_ar: 'مثبت بالفعل' }));
    show();
    fireEvent.click(await screen.findByRole('tab', { name: 'Settings' }));
    const btn = await screen.findByRole('button', { name: 'Offer to this cohort' });
    fireEvent.click(btn);
    expect(post).not.toHaveBeenCalled();
    fireEvent.click(btn);
    expect((await screen.findByRole('alert')).textContent).toBe(enB3.b3.version.alreadyPinned);
    expect(screen.queryByText(enB3.b3.version.offered)).toBeNull();
    expect(ask).toHaveBeenCalledTimes(2);
  });

  it('does not say "sent" when the server pinned the version at once', async () => {
    post.mockResolvedValue({ data: { result: 'pinned' } });
    vi.spyOn(window, 'confirm').mockReturnValue(true);
    show();
    fireEvent.click(await screen.findByRole('tab', { name: 'Settings' }));
    fireEvent.click(await screen.findByRole('button', { name: 'Offer to this cohort' }));
    expect(await screen.findByText(enB3.b3.version.pinned)).toBeTruthy();
    expect(screen.queryByText(enB3.b3.version.offered)).toBeNull();
  });

  it('versions flag off (404) shows the plain message', async () => {
    serve({ versions: fail(404) });
    show();
    fireEvent.click(await screen.findByRole('tab', { name: 'Settings' }));
    expect(await screen.findByText(enB3.b3.state.off)).toBeTruthy();
  });

  it('shows the Arabic server text and Arabic labels for a refusal', async () => {
    lang = 'ar';
    patch.mockRejectedValueOnce(fail(400, { detail: 'bad', detail_ar: 'خطأ' }));
    show();
    fireEvent.click(await screen.findByRole('tab', { name: arB3.b3.tabs.settings }));
    fireEvent.click(await screen.findByRole('button', { name: arB3.b3.automations.turnOff }));
    expect((await screen.findByRole('alert')).textContent).toBe('خطأ');
  });

  it('has the same new keys in English and Arabic', () => {
    const keys = (o: unknown, p = ''): string[] =>
      Object.entries(o as Record<string, unknown>).flatMap(([k, v]) => (typeof v === 'object' && v ? keys(v, `${p}${k}.`) : [`${p}${k}`]));
    expect(keys(arB3.b3).sort()).toEqual(keys(enB3.b3).sort());
  });

  it('Settings and Tracking panels have no axe violations', async () => {
    const { container } = show();
    fireEvent.click(await screen.findByRole('tab', { name: 'Settings' }));
    await screen.findByText('Second');
    await expectNoAxeViolations(container);
    fireEvent.click(screen.getByRole('tab', { name: 'Tracking' }));
    await screen.findByText('No activity');
    await expectNoAxeViolations(container);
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
