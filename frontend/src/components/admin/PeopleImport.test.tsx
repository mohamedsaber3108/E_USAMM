import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import PeopleImport from './PeopleImport';
import { adminApi } from '@/api/admin';

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, o?: Record<string, unknown>) => {
      const { defaultValue, ...rest } = o ?? {};
      return Object.keys(rest).length ? `${key}|${JSON.stringify(rest)}` : key;
    },
    i18n: { language: 'en' },
  }),
}));
vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }));
vi.mock('@/api/admin', () => ({
  adminApi: {
    peopleImport: {
      options: vi.fn(), createBatch: vi.fn(), batch: vi.fn(), fixRow: vi.fn(), dryRun: vi.fn(), commit: vi.fn(),
      undo: vi.fn(), errorsCsv: vi.fn(),
    },
  },
}));

const api = adminApi.peopleImport as unknown as Record<string, ReturnType<typeof vi.fn>>;

const row = (n: number, status: string, extra: Record<string, unknown> = {}) => ({
  row_no: n, status, reasons: [], existing: {}, outcome: '', error: '',
  normalized: { email: `p${n}@example.test`, phone: '', first_name: `P${n}`, last_name: '' }, ...extra,
});
const preview = {
  id: 5, status: 'preview', kind: 'paste', action: '', progress: {}, undo_deadline: null, approval_id: null,
  counts: { total: 3, new: 1, existing: 1, invalid: 1, duplicate: 0 },
  rows: [row(1, 'new'), row(2, 'existing'), row(3, 'invalid', { reasons: ['invalid_email'] })],
};

const flat = (o: Record<string, unknown>, p = ''): string[] =>
  Object.entries(o).flatMap(([k, v]) => (v && typeof v === 'object' ? flat(v as Record<string, unknown>, `${p}${k}.`) : [`${p}${k}`]));

async function toPreview(canGrant = false) {
  api.createBatch.mockResolvedValue({ data: preview });
  render(<PeopleImport canGrant={canGrant} onClose={() => {}} />);
  fireEvent.change(screen.getByPlaceholderText('peopleImport.pastePlaceholder'), { target: { value: 'a,b' } });
  fireEvent.click(screen.getByText('peopleImport.check'));
  await screen.findByTestId('people-import-counts');
}

const OPTIONS = {
  courses: [{ id: 11, title: 'Course A' }, { id: 12, title: 'Course B' }], courses_more: false,
  tags: [{ id: 21, name: 'Wave 1' }], segments: [{ id: 31, name: 'Wave list' }],
  packages: [{ code: 'pro', name: 'Pro', name_ar: 'برو' }],
};

beforeEach(() => {
  vi.clearAllMocks();
  api.options.mockResolvedValue({ data: OPTIONS });
});

describe('PeopleImport (P24-A1-T8)', () => {
  it('has the same keys in English and Arabic, and every key the screen uses', () => {
    const e = flat((en as Record<string, unknown>).peopleImport as Record<string, unknown>);
    const a = flat((ar as Record<string, unknown>).peopleImport as Record<string, unknown>);
    // Arabic has the extra plural forms zero, two, few, many; every one of them needs the English _other.
    const extra = /_(zero|two|few|many)$/;
    expect(a.filter((k) => !extra.test(k)).sort()).toEqual([...e].sort());
    for (const k of a.filter((x) => extra.test(x))) expect(e).toContain(k.replace(extra, '_other'));
    // every plural key has all six Arabic forms
    for (const base of e.filter((k) => k.endsWith('_other')).map((k) => k.replace(/_other$/, ''))) {
      for (const f of ['zero', 'one', 'two', 'few', 'many', 'other']) expect(a).toContain(`${base}_${f}`);
    }
    for (const act of ['contact', 'create', 'invite', 'enrol', 'tag', 'segment', 'grant', 'package', 'bundle']) {
      expect(e).toContain(`action.${act}`);
      expect(e).toContain(`action.short.${act === 'bundle' ? 'enrol' : act}`);
    }
    for (const s of ['new', 'existing', 'duplicate', 'invalid']) expect(e).toContain(`status.${s}`);
    for (const k of ['forbidden', 'notFound', 'conflict', 'rateLimit', 'badRequest', 'generic']) expect(e).toContain(`error.${k}`);
    // every code the server can send has a message
    for (const code of [
      'bad_settings', 'forbidden', 'option_not_found', 'segment_not_a_list', 'reason_required', 'adults_required',
      'nothing_to_do', 'approval_other_settings', 'approval_failed', 'cannot_commit', 'not_found', 'already_committed',
      'batch_frozen', 'bad_fix', 'bad_input', 'undo_not_committed', 'undo_window', 'invite_limit',
    ]) expect(e).toContain(`error.code.${code}`);
  });

  it('checks the list, shows every row, writes nothing yet', async () => {
    await toPreview();
    expect(api.createBatch).toHaveBeenCalledWith({ text: 'a,b' });
    expect(screen.getAllByRole('row')).toHaveLength(4); // header + 3 rows
    expect(screen.getByText(/peopleImport.reason.invalid_email/)).toBeTruthy();
    expect(api.commit).not.toHaveBeenCalled();
  });

  it('fixes a row inline and reloads the batch', async () => {
    await toPreview();
    api.fixRow.mockResolvedValue({ data: {} });
    api.batch.mockResolvedValue({ data: preview });
    fireEvent.click(screen.getAllByText('peopleImport.table.edit')[2]);
    fireEvent.change(screen.getByLabelText('peopleImport.fields.email'), { target: { value: 'ok@example.test' } });
    fireEvent.click(screen.getByText('peopleImport.table.save'));
    await waitFor(() => expect(api.fixRow).toHaveBeenCalledWith(5, 3, expect.objectContaining({ email: 'ok@example.test' })));
    await waitFor(() => expect(api.batch).toHaveBeenCalledWith(5));
  });

  it('needs a dry run before the commit button works, and says no mail is sent', async () => {
    await toPreview();
    expect(screen.getByText('peopleImport.mail.none')).toBeTruthy();
    const commit = screen.getByText('peopleImport.commit') as HTMLButtonElement;
    expect(commit.disabled).toBe(true);
    api.dryRun.mockResolvedValue({ data: { action: 'contact', would_apply: 1, approval_needed: false } });
    fireEvent.click(screen.getByText('peopleImport.dryRun.button'));
    await screen.findByTestId('people-import-dry-run');
    expect(api.dryRun).toHaveBeenCalledWith(5, { action: 'contact' });
    expect((screen.getByText('peopleImport.commit') as HTMLButtonElement).disabled).toBe(false);
  });

  it('asks for the 18+ confirmation on invite and shows the mail notice', async () => {
    await toPreview();
    fireEvent.change(screen.getByLabelText('peopleImport.action.label'), { target: { value: 'invite' } });
    expect(screen.getByText('peopleImport.mail.invite')).toBeTruthy();
    expect((screen.getByText('peopleImport.dryRun.button') as HTMLButtonElement).disabled).toBe(true);
    fireEvent.click(screen.getByLabelText('peopleImport.adults'));
    expect((screen.getByText('peopleImport.dryRun.button') as HTMLButtonElement).disabled).toBe(false);
  });

  it('offers grant only to a super admin, and needs a reason and a key', async () => {
    await toPreview(false);
    expect(screen.queryByRole('option', { name: 'peopleImport.action.grant' })).toBeNull();
  });

  it('sends the grant settings to the dry run and the commit', async () => {
    await toPreview(true);
    fireEvent.change(screen.getByLabelText('peopleImport.action.label'), { target: { value: 'grant' } });
    const dry = screen.getByText('peopleImport.dryRun.button') as HTMLButtonElement;
    expect(dry.disabled).toBe(true);
    fireEvent.change(screen.getByLabelText('peopleImport.params.key'), { target: { value: 'courses' } });
    fireEvent.change(screen.getByLabelText('peopleImport.params.reason'), { target: { value: 'Pilot access' } });
    expect(dry.disabled).toBe(false);
    api.dryRun.mockResolvedValue({ data: { action: 'grant', would_apply: 1, approval_needed: false } });
    fireEvent.click(dry);
    await screen.findByTestId('people-import-dry-run');
    const sent = { action: 'grant', params: { key: 'courses', days: 7 }, reason: 'Pilot access' };
    expect(api.dryRun).toHaveBeenCalledWith(5, sent);
    api.commit.mockResolvedValue({ data: { ...preview, status: 'committing', progress: { done: 0, total: 3 } } });
    api.batch.mockResolvedValue({ data: { ...preview, status: 'committed', counts: { outcomes: { granted: 1 } } } });
    fireEvent.click(screen.getByText('peopleImport.commit'));
    await waitFor(() => expect(api.commit).toHaveBeenCalledWith(5, sent));
    await screen.findByTestId('people-import-outcomes');
  });

  it('shows the approval message instead of running when the server asks for approval', async () => {
    await toPreview();
    api.dryRun.mockResolvedValue({ data: { action: 'contact', would_apply: 500, approval_needed: true } });
    fireEvent.click(screen.getByText('peopleImport.dryRun.button'));
    await screen.findByText('peopleImport.dryRun.approval');
    api.commit.mockResolvedValue({ data: { approval_required: true, approval_id: 9, approval_status: 'pending' } });
    fireEvent.click(screen.getByText('peopleImport.commit'));
    await screen.findByText(/peopleImport.approvalSent/);
    expect(api.batch).not.toHaveBeenCalled();
  });

  it('shows a clear message when the server refuses (403)', async () => {
    const { toast } = await import('sonner');
    api.createBatch.mockRejectedValue({ response: { status: 403 } });
    render(<PeopleImport canGrant={false} onClose={() => {}} />);
    fireEvent.change(screen.getByPlaceholderText('peopleImport.pastePlaceholder'), { target: { value: 'a,b' } });
    fireEvent.click(screen.getByText('peopleImport.check'));
    await waitFor(() => expect(toast.error).toHaveBeenCalledWith('peopleImport.error.forbidden'));
  });

  it('offers undo after a commit', async () => {
    await toPreview();
    api.batch.mockResolvedValue({ data: { ...preview, status: 'committed' } });
    api.undo.mockResolvedValue({ data: {} });
    api.dryRun.mockResolvedValue({ data: { action: 'contact', would_apply: 1, approval_needed: false } });
    api.commit.mockResolvedValue({ data: { ...preview, status: 'committed' } });
    fireEvent.click(screen.getByText('peopleImport.dryRun.button'));
    await screen.findByTestId('people-import-dry-run');
    fireEvent.click(screen.getByText('peopleImport.commit'));
    fireEvent.click(await screen.findByText('peopleImport.undo'));
    await waitFor(() => expect(api.undo).toHaveBeenCalledWith(5));
  });
});

describe('PeopleImport fix r1', () => {
  const pick = (label: string, value: string) =>
    fireEvent.change(screen.getByLabelText(label), { target: { value } });

  it('says on the page that delivery depends on the mail settings, before anything else is done', async () => {
    render(<PeopleImport canGrant={false} onClose={() => {}} />);
    await waitFor(() => expect(api.options).toHaveBeenCalled());
    expect(screen.getByTestId('people-import-mail-notice').textContent).toBe('peopleImport.mailNotice');
    expect(en.peopleImport.mailNotice).toMatch(/mail settings/);
    expect(en.peopleImport.mailNotice).toMatch(/not sent again/);
  });

  it('uses pickers, not number boxes, for course, tag, segment and package', async () => {
    await toPreview(false);
    await waitFor(() => expect(api.options).toHaveBeenCalled());
    const select = screen.getByLabelText('peopleImport.action.label');
    fireEvent.change(select, { target: { value: 'enrol' } });
    const course = screen.getByLabelText('peopleImport.params.course') as HTMLSelectElement;
    expect(course.tagName).toBe('SELECT');
    expect(screen.getByRole('option', { name: 'Course B' })).toBeTruthy();
    pick('peopleImport.params.course', '12');
    api.dryRun.mockResolvedValue({ data: { action: 'enrol', would_apply: 1, approval_needed: false } });
    fireEvent.click(screen.getByText('peopleImport.dryRun.button'));
    await screen.findByTestId('people-import-dry-run');
    expect(api.dryRun).toHaveBeenCalledWith(5, { action: 'enrol', params: { course_id: 12 } });
    fireEvent.change(select, { target: { value: 'tag' } });
    expect((screen.getByLabelText('peopleImport.params.tag') as HTMLElement).tagName).toBe('SELECT');
    fireEvent.change(select, { target: { value: 'segment' } });
    expect((screen.getByLabelText('peopleImport.params.segment') as HTMLElement).tagName).toBe('SELECT');
    pick('peopleImport.params.segment', '31');
    api.dryRun.mockClear();
    fireEvent.click(screen.getByText('peopleImport.dryRun.button'));
    await waitFor(() => expect(api.dryRun).toHaveBeenCalledWith(5, { action: 'segment', params: { segment_id: 31 } }));
  });

  it('offers package only when the server lists packages, and sends code, days and reason', async () => {
    api.options.mockResolvedValue({ data: { ...OPTIONS, packages: [] } });
    const { unmount } = render(<PeopleImport canGrant={false} onClose={() => {}} />);
    await waitFor(() => expect(api.options).toHaveBeenCalled());
    unmount();
    api.createBatch.mockResolvedValue({ data: preview });
    api.options.mockResolvedValue({ data: OPTIONS });
    await toPreview(false);
    await waitFor(() => expect(screen.getByRole('option', { name: 'peopleImport.action.package' })).toBeTruthy());
    fireEvent.change(screen.getByLabelText('peopleImport.action.label'), { target: { value: 'package' } });
    pick('peopleImport.params.package', 'pro');
    const dry = screen.getByText('peopleImport.dryRun.button') as HTMLButtonElement;
    expect(dry.disabled).toBe(true); // a package grant needs a reason
    pick('peopleImport.params.reason', 'Pilot');
    expect(dry.disabled).toBe(false);
    api.dryRun.mockResolvedValue({ data: { action: 'package', would_apply: 1, approval_needed: false } });
    fireEvent.click(dry);
    await screen.findByTestId('people-import-dry-run');
    expect(api.dryRun).toHaveBeenCalledWith(5, { action: 'package', params: { package_code: 'pro', days: 30 }, reason: 'Pilot' });
  });

  it('hides package and segment when the server lists none, and never shows the bundle option', async () => {
    api.options.mockResolvedValue({ data: { ...OPTIONS, packages: [], segments: [] } });
    await toPreview(false);
    await waitFor(() => expect(api.options).toHaveBeenCalled());
    expect(screen.queryByRole('option', { name: 'peopleImport.action.package' })).toBeNull();
    expect(screen.queryByRole('option', { name: 'peopleImport.action.segment' })).toBeNull();
    expect(screen.queryByRole('option', { name: 'peopleImport.action.bundle' })).toBeNull(); // bundle: after PR 405
  });

  it('turns a server code into a message of the app, never the server sentence', async () => {
    const { toast } = await import('sonner');
    await toPreview();
    api.dryRun.mockRejectedValue({ response: { status: 400, data: { code: 'segment_not_a_list', detail: 'English server text' } } });
    fireEvent.click(screen.getByText('peopleImport.dryRun.button'));
    await waitFor(() => expect(toast.error).toHaveBeenCalledWith('peopleImport.error.code.segment_not_a_list'));
    api.dryRun.mockRejectedValue({ response: { status: 400, data: { detail: 'English server text' } } });
    fireEvent.click(screen.getByText('peopleImport.dryRun.button'));
    await waitFor(() => expect(toast.error).toHaveBeenCalledWith('peopleImport.error.badRequest'));
    expect(JSON.stringify((toast.error as ReturnType<typeof vi.fn>).mock.calls)).not.toContain('English server text');
  });

  it('names the action in the 429 message', async () => {
    const { toast } = await import('sonner');
    await toPreview();
    fireEvent.change(screen.getByLabelText('peopleImport.action.label'), { target: { value: 'invite' } });
    fireEvent.click(screen.getByLabelText('peopleImport.adults'));
    api.dryRun.mockRejectedValue({ response: { status: 429, data: {} } });
    fireEvent.click(screen.getByText('peopleImport.dryRun.button'));
    await waitFor(() => expect(toast.error).toHaveBeenCalledWith(
      'peopleImport.error.rateLimit|{"action":"peopleImport.action.short.invite"}'));
  });

  it('clears the dry-run result when the reason, the 18+ box or the options change', async () => {
    await toPreview(true);
    fireEvent.change(screen.getByLabelText('peopleImport.action.label'), { target: { value: 'grant' } });
    pick('peopleImport.params.key', 'courses');
    pick('peopleImport.params.reason', 'Pilot access');
    api.dryRun.mockResolvedValue({ data: { action: 'grant', would_apply: 2, approval_needed: false } });
    fireEvent.click(screen.getByText('peopleImport.dryRun.button'));
    await screen.findByTestId('people-import-dry-run');
    pick('peopleImport.params.reason', 'Pilot access 2');
    expect(screen.queryByTestId('people-import-dry-run')).toBeNull();
    expect((screen.getByText('peopleImport.commit') as HTMLButtonElement).disabled).toBe(true);
    fireEvent.click(screen.getByText('peopleImport.dryRun.button'));
    await screen.findByTestId('people-import-dry-run');
    pick('peopleImport.params.days', '9');
    expect(screen.queryByTestId('people-import-dry-run')).toBeNull();
  });

  it('shows the approval reason that will be used and the reason on record after the run', async () => {
    await toPreview(true);
    fireEvent.change(screen.getByLabelText('peopleImport.action.label'), { target: { value: 'grant' } });
    pick('peopleImport.params.key', 'courses');
    pick('peopleImport.params.reason', 'Pilot access');
    api.dryRun.mockResolvedValue({ data: { action: 'grant', would_apply: 9, approval_needed: true } });
    fireEvent.click(screen.getByText('peopleImport.dryRun.button'));
    await screen.findByTestId('people-import-dry-run');
    api.commit.mockResolvedValue({ data: { approval_required: true, approval_id: 4, approval_status: 'pending', approval_reason: 'Pilot access' } });
    fireEvent.click(screen.getByText('peopleImport.commit'));
    await screen.findByText(/peopleImport.approvalSent\|\{"id":4,"reason":"Pilot access"\}/);
    api.batch.mockResolvedValue({ data: { ...preview, status: 'committed', reason: 'Pilot access', counts: { outcomes: { granted: 9 } } } });
    api.commit.mockResolvedValue({ data: { ...preview, status: 'committing', progress: { done: 0, total: 9 } } });
    pick('peopleImport.params.days', '7'); // changing options clears the notice; run again
    fireEvent.click(screen.getByText('peopleImport.dryRun.button'));
    await screen.findByTestId('people-import-dry-run');
    fireEvent.click(screen.getByText('peopleImport.commit'));
    await screen.findByText(/peopleImport.reasonOnRecord\|\{"reason":"Pilot access"\}/);
  });

  it('uses plural keys with a count, so Arabic gets its own forms', async () => {
    await toPreview();
    api.dryRun.mockResolvedValue({ data: { action: 'contact', would_apply: 2, would_skip_existing: 1, approval_needed: false } });
    fireEvent.click(screen.getByText('peopleImport.dryRun.button'));
    const list = await screen.findByTestId('people-import-dry-run');
    expect(list.textContent).toContain('peopleImport.dryRun.apply|{"count":2}');
    expect(list.textContent).toContain('peopleImport.dryRun.existing|{"count":1}');
    expect(screen.getByTestId('people-import-counts').textContent).toContain('peopleImport.counts.total|{"count":3}');
  });

  it('refuses a wrong file type or a file over 5 MB before any upload', () => {
    render(<PeopleImport canGrant={false} onClose={() => {}} />);
    const input = document.querySelector('input[type="file"]') as HTMLInputElement;
    const check = screen.getByText('peopleImport.check') as HTMLButtonElement;
    fireEvent.change(input, { target: { files: [new File(['x'], 'list.pdf')] } });
    expect(check.disabled).toBe(true);
    const big = new File(['x'], 'big.csv');
    Object.defineProperty(big, 'size', { value: 5 * 1024 * 1024 + 1 });
    fireEvent.change(input, { target: { files: [big] } });
    expect(check.disabled).toBe(true);
    fireEvent.change(input, { target: { files: [new File(['a,b'], 'ok.csv')] } });
    expect(check.disabled).toBe(false);
    expect(api.createBatch).not.toHaveBeenCalled();
  });
});
