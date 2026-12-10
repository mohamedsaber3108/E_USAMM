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
      createBatch: vi.fn(), batch: vi.fn(), fixRow: vi.fn(), dryRun: vi.fn(), commit: vi.fn(), undo: vi.fn(),
      errorsCsv: vi.fn(),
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

beforeEach(() => {
  vi.clearAllMocks();
});

describe('PeopleImport (P24-A1-T8)', () => {
  it('has the same keys in English and Arabic, and every key the screen uses', () => {
    const e = flat((en as Record<string, unknown>).peopleImport as Record<string, unknown>);
    const a = flat((ar as Record<string, unknown>).peopleImport as Record<string, unknown>);
    expect(a.sort()).toEqual([...e].sort());
    for (const act of ['contact', 'create', 'invite', 'enrol', 'tag', 'grant']) expect(e).toContain(`action.${act}`);
    for (const s of ['new', 'existing', 'duplicate', 'invalid']) expect(e).toContain(`status.${s}`);
    for (const k of ['forbidden', 'notFound', 'conflict', 'rateLimit', 'generic']) expect(e).toContain(`error.${k}`);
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
