import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import client from '@/api/client';
import { programGradingApi } from '@/api/programGrading';
import AdminGradingQueue from './AdminGradingQueue';
import { ADMIN_NAV_GROUPS, isNavItemVisible } from '@/admin/design/navConfig';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import wg1En from '@/i18n/modules/wg1.en.json';
import wg1Ar from '@/i18n/modules/wg1.ar.json';

let lang = 'en';

function translate(key: string, opts?: Record<string, unknown>) {
  const dict = lang === 'ar' ? wg1Ar : wg1En;
  const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
  const s = typeof v === 'string' ? v : key;
  return s.replace(/\{\{(\w+)\}\}/g, (_, n) => String(opts?.[n] ?? ''));
}

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({ t: translate, i18n: { language: lang } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/contexts/AuthContext', () => ({ useAuth: () => ({ user: { id: 5 } }) }));
vi.mock('@/api/client', () => ({ default: { get: vi.fn() } }));
vi.mock('@/api/programGrading', async (orig) => {
  const actual = await orig<typeof import('@/api/programGrading')>();
  return { ...actual, programGradingApi: { queue: vi.fn(), assignments: vi.fn(), claim: vi.fn(), grade: vi.fn() } };
});

const api = programGradingApi as unknown as Record<string, ReturnType<typeof vi.fn>>;
const get = client.get as unknown as ReturnType<typeof vi.fn>;

const item = {
  id: 31, assignment: 9, user: 11, user_email: 'ann@t.com', attempt: 1, text: 'My answer text', link_url: '',
  has_file: false, original_name: '', file_size: null, is_late: false, submitted_at: '2026-12-01T10:00:00Z',
  claimed_by: null, claimed_at: null, ai_use_declaration: '', grade: null,
};
const plainAssignment = { id: 9, title_en: 'Essay', title_ar: 'مقال', max_points: 10, rubric: null };
const rubricAssignment = {
  ...plainAssignment,
  rubric: [{ key: 'a', title_en: 'Clarity', max_points: 6 }, { key: 'b', title_en: 'Depth', max_points: 4 }],
};

function wrap() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter><AdminGradingQueue /></MemoryRouter>
    </QueryClientProvider>,
  );
}

async function openCohort() {
  fireEvent.change(await screen.findByLabelText('Cohort'), { target: { value: '7' } });
}

beforeEach(() => {
  lang = 'en';
  Object.values(api).forEach((f) => f.mockReset());
  get.mockReset();
  get.mockResolvedValue({ data: { results: [{ id: 7, name: 'Spring', program_title_en: 'Marketing', program_title_ar: 'التسويق' }] } });
  api.queue.mockResolvedValue({ data: { results: [item] } });
  api.assignments.mockResolvedValue({ data: { results: [plainAssignment] } });
  api.claim.mockResolvedValue({ data: { ...item, claimed_by: 5 } });
  api.grade.mockResolvedValue({ data: item });
});

describe('AdminGradingQueue', () => {
  it('shows the loading state, then the queue rows', async () => {
    wrap();
    await openCohort();
    expect(screen.getByText('Loading...')).toBeTruthy();
    expect(await screen.findByTestId('wg1-row-31')).toBeTruthy();
    expect(screen.getByText('ann@t.com')).toBeTruthy();
    expect(screen.getByText('Essay')).toBeTruthy();
    expect(api.queue).toHaveBeenCalledWith(7);
  });

  it('shows the empty state', async () => {
    api.queue.mockResolvedValue({ data: { results: [] } });
    wrap();
    await openCohort();
    expect((await screen.findByTestId('wg1-empty')).textContent).toBe('Nothing waits for grading.');
  });

  it('shows an error state when the queue fails', async () => {
    api.queue.mockRejectedValue({ response: { status: 500 } });
    wrap();
    await openCohort();
    expect(await screen.findByTestId('wg1-load-error')).toBeTruthy();
  });

  it('shows the 403 state for a user with no grading role', async () => {
    api.queue.mockRejectedValue({ response: { status: 403 } });
    wrap();
    await openCohort();
    expect(await screen.findByTestId('wg1-forbidden')).toBeTruthy();
    expect(screen.queryByTestId('wg1-row-31')).toBeNull();
  });

  it('shows the off state on 404', async () => {
    api.queue.mockRejectedValue({ response: { status: 404 } });
    wrap();
    await openCohort();
    expect(await screen.findByTestId('wg1-off')).toBeTruthy();
  });

  it('claims an item on open and submits a points grade', async () => {
    wrap();
    await openCohort();
    fireEvent.click(await screen.findByTestId('wg1-open-31'));
    expect(await screen.findByTestId('wg1-detail')).toBeTruthy();
    expect(api.claim).toHaveBeenCalledWith(7, 31);
    expect(screen.getByTestId('wg1-answer').textContent).toBe('My answer text');
    fireEvent.change(screen.getByLabelText('Points (0 to 10)'), { target: { value: '8' } });
    fireEvent.change(screen.getByLabelText('Feedback'), { target: { value: 'Good' } });
    fireEvent.click(screen.getByTestId('wg1-save'));
    await waitFor(() => expect(api.grade).toHaveBeenCalledWith(7, 31, { feedback: 'Good', release: false, points: 8 }));
    expect((await screen.findByTestId('wg1-message')).textContent).toBe('The grade was saved.');
  });

  it('sends rubric scores and releases', async () => {
    api.assignments.mockResolvedValue({ data: { results: [rubricAssignment] } });
    wrap();
    await openCohort();
    fireEvent.click(await screen.findByTestId('wg1-open-31'));
    fireEvent.change(await screen.findByLabelText('Clarity (0 to 6)'), { target: { value: '5' } });
    fireEvent.change(screen.getByLabelText('Depth (0 to 4)'), { target: { value: '3' } });
    fireEvent.click(screen.getByTestId('wg1-release'));
    await waitFor(() =>
      expect(api.grade).toHaveBeenCalledWith(7, 31, { feedback: '', release: true, rubric_scores: { a: 5, b: 3 } }),
    );
    expect((await screen.findByTestId('wg1-message')).textContent).toBe('The grade was released.');
  });

  it('keeps the form open and shows the server text when the grade is refused', async () => {
    api.grade.mockRejectedValue({ response: { status: 409, data: { detail_en: 'Held by another grader.' } } });
    wrap();
    await openCohort();
    fireEvent.click(await screen.findByTestId('wg1-open-31'));
    fireEvent.change(await screen.findByLabelText('Points (0 to 10)'), { target: { value: '4' } });
    fireEvent.click(screen.getByTestId('wg1-save'));
    expect((await screen.findByTestId('wg1-error')).textContent).toBe('Held by another grader.');
    expect(screen.getByTestId('wg1-detail')).toBeTruthy();
  });

  it('stays on the list when another grader holds the item', async () => {
    api.claim.mockRejectedValue({ response: { status: 409, data: {} } });
    wrap();
    await openCohort();
    fireEvent.click(await screen.findByTestId('wg1-open-31'));
    expect((await screen.findByTestId('wg1-claim-error')).textContent).toBe('You cannot grade this item now.');
    expect(screen.queryByTestId('wg1-detail')).toBeNull();
  });

  it('renders in Arabic from the Arabic side file', async () => {
    lang = 'ar';
    wrap();
    fireEvent.change(await screen.findByLabelText(wg1Ar.wg1.pickCohort), { target: { value: '7' } });
    expect(await screen.findByTestId('wg1-row-31')).toBeTruthy();
    expect(screen.getByText(wg1Ar.wg1.title)).toBeTruthy();
    expect(screen.getByTestId('wg1-page').getAttribute('dir')).toBe('rtl');
  });
});

describe('grading queue nav entry', () => {
  const entry = ADMIN_NAV_GROUPS.flatMap((g) => g.items).find((i) => i.path === '/admin/programs/grading')!;
  it('is hidden while the assignments flag is off and shown when it is on', () => {
    expect(entry.flag).toBe('PROGRAMS_ASSIGNMENTS_ENABLED');
    expect(isNavItemVisible(entry, () => false)).toBe(false);
    expect(isNavItemVisible(entry, (f) => f === 'PROGRAMS_ASSIGNMENTS_ENABLED')).toBe(true);
  });
  it('has an English and an Arabic label', () => {
    expect(en.adminNav.items.gradingQueue).toBeTruthy();
    expect(ar.adminNav.items.gradingQueue).toBeTruthy();
  });
});
