import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor, within } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '../../i18n/en.json';
import ar from '../../i18n/ar.json';
import fixEn from '../../i18n/modules/c6-fix1.en.json';
import fixAr from '../../i18n/modules/c6-fix1.ar.json';

const all = { ...en, ...fixEn } as Record<string, unknown>;

const mail = vi.hoisted(() => ({
  list: vi.fn(), draft: vi.fn(), edit: vi.fn(), approve: vi.fn(), reject: vi.fn(), assign: vi.fn(),
  handled: vi.fn(), classify: vi.fn(),
}));
vi.mock('@/api/admin', () => ({ adminApi: { inbox: { mail } } }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (k: string, o?: Record<string, unknown>) => {
      let cur: unknown = all;
      for (const p of k.split('.')) cur = (cur as Record<string, unknown> | undefined)?.[p];
      return typeof cur === 'string' ? cur.replace(/\{\{(\w+)\}\}/g, (_, n) => String(o?.[n] ?? '')) : k;
    },
    i18n: { language: 'en' },
  }),
}));

import InboxMailPanel, { slaParts } from './InboxMailPanel';

const future = new Date(Date.now() + 5 * 3600 * 1000).toISOString();
const base = {
  sender_email: 'ann@t.local', subject: 'Help', body_text: 'Hello', received_at: '2026-12-17T10:00:00Z', category: 'question',
  urgent: false, human_only: false, review_state: 'new', draft_text: '', draft_confidence: null, draft_sources: [],
  edited: false, assigned_to: null, assigned_to_email: null, reject_reason: '', sla_due_at: future, sla_breached: false,
};
const drafted = { ...base, id: 1, review_state: 'drafted', draft_text: 'Press Start.', draft_confidence: 0.8,
  draft_sources: [{ type: 'course', id: 3, title: 'Python Basics' }] };
const crisis = { ...base, id: 2, subject: 'Crisis', category: 'crisis', urgent: true, human_only: true };
const refund = { ...base, id: 3, category: 'payment', human_only: true };
const plain = { ...base, id: 4 };

function renderPanel(rows: unknown[]) {
  mail.list.mockResolvedValue({ data: { count: rows.length, offset: 0, ai_draft_enabled: true, results: rows } });
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={qc}><InboxMailPanel userId={9} /></QueryClientProvider>);
}

beforeEach(() => {
  vi.clearAllMocks();
  mail.classify.mockResolvedValue({ data: { classified: 0 } });
});

describe('InboxMailPanel', () => {
  it('shows the AI draft with confidence and sources beside the mail', async () => {
    renderPanel([drafted]);
    const card = await screen.findByTestId('mail-1');
    expect(within(card).getByText('AI draft')).toBeTruthy();
    expect(within(card).getByText('Confidence 80%')).toBeTruthy();
    expect(within(card).getByText('Python Basics')).toBeTruthy();
    expect(within(card).getByText('Press Start.')).toBeTruthy();
  });

  it('urgent mail has a badge, no draft button and says human reply only', async () => {
    renderPanel([crisis, refund]);
    const card = await screen.findByTestId('mail-2');
    expect(within(card).getByText('Urgent')).toBeTruthy();
    expect(within(card).getAllByText(en.adminInbox.mail.humanOnly).length).toBe(1);
    expect(within(card).queryByRole('button', { name: en.adminInbox.mail.makeDraft })).toBeNull();
    expect(within(card).queryByRole('button', { name: en.adminInbox.mail.approve })).toBeNull();
    const never = screen.getByTestId('mail-3');
    expect(within(never).queryByRole('button', { name: en.adminInbox.mail.makeDraft })).toBeNull();
    expect(within(never).getByText(en.adminInbox.mail.humanOnly)).toBeTruthy();
  });

  it('writes a draft for ordinary mail', async () => {
    mail.draft.mockResolvedValue({ data: {} });
    renderPanel([plain]);
    fireEvent.click(await screen.findByRole('button', { name: en.adminInbox.mail.makeDraft }));
    await waitFor(() => expect(mail.draft).toHaveBeenCalledWith(4));
    expect(await screen.findByText(en.adminInbox.mail.done.draft)).toBeTruthy();
  });

  it('approves and announces it in a live region', async () => {
    mail.approve.mockResolvedValue({ data: { outbox_id: 7 } });
    renderPanel([drafted]);
    fireEvent.click(await screen.findByRole('button', { name: 'Approve' }));
    await waitFor(() => expect(mail.approve).toHaveBeenCalledWith(1));
    const note = await screen.findByText(fixEn.c6Fix1.approvedQueued);
    expect(note.getAttribute('aria-live')).toBe('polite');
    await waitFor(() => expect(document.activeElement).toBe(note));
  });

  it('says plainly when approving queued nothing', async () => {
    mail.approve.mockResolvedValue({ data: { outbox_id: null } });
    renderPanel([drafted]);
    fireEvent.click(await screen.findByRole('button', { name: 'Approve' }));
    expect(await screen.findByText(fixEn.c6Fix1.approvedNoOutbox)).toBeTruthy();
  });

  it('shows an approved draft in a disabled box with no edit button', async () => {
    renderPanel([{ ...drafted, review_state: 'approved' }]);
    const box = (await screen.findByLabelText(fixEn.c6Fix1.lockedBox)) as HTMLTextAreaElement;
    expect(box.disabled).toBe(true);
    expect(screen.queryByRole('button', { name: 'Edit' })).toBeNull();
    expect(screen.getByText(fixEn.c6Fix1.lockedNote)).toBeTruthy();
  });

  it('shows the server refusal when an edit comes back 409', async () => {
    mail.edit.mockRejectedValue({ response: { data: { code: 'already_final' } } });
    renderPanel([drafted]);
    fireEvent.click(await screen.findByRole('button', { name: 'Edit' }));
    fireEvent.click(screen.getByRole('button', { name: en.adminInbox.mail.save }));
    const alert = await screen.findByRole('alert');
    expect(alert.textContent).toBe(fixEn.c6Fix1.editRefused);
  });

  it('urgent mail has Mark handled and no Reject', async () => {
    mail.handled.mockResolvedValue({ data: {} });
    renderPanel([{ ...crisis, status: 'new' }]);
    const card = await screen.findByTestId('mail-2');
    expect(within(card).queryByRole('button', { name: 'Reject' })).toBeNull();
    fireEvent.click(within(card).getByRole('button', { name: fixEn.c6Fix1.markHandled }));
    await waitFor(() => expect(mail.handled).toHaveBeenCalledWith(2));
    expect(await screen.findByText(fixEn.c6Fix1.doneHandled)).toBeTruthy();
  });

  it('filters reset to the first page and are sent to the server', async () => {
    renderPanel([plain]);
    fireEvent.change(await screen.findByLabelText(fixEn.c6Fix1.filters.status), { target: { value: 'handled' } });
    fireEvent.click(screen.getByLabelText(fixEn.c6Fix1.filters.urgentOnly));
    await waitFor(() => expect(mail.list).toHaveBeenLastCalledWith(expect.objectContaining({ status: 'handled', urgent: true, offset: 0, limit: 20 })));
  });

  it('pages forward and back with the pager', async () => {
    mail.list.mockResolvedValue({ data: { count: 45, offset: 0, limit: 20, ai_draft_enabled: true, results: [plain] } });
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(<QueryClientProvider client={qc}><InboxMailPanel userId={9} /></QueryClientProvider>);
    const next = (await screen.findByRole('button', { name: fixEn.c6Fix1.pager.next })) as HTMLButtonElement;
    const prev = screen.getByRole('button', { name: fixEn.c6Fix1.pager.prev }) as HTMLButtonElement;
    expect(prev.disabled).toBe(true);
    fireEvent.click(next);
    await waitFor(() => expect(mail.list).toHaveBeenLastCalledWith(expect.objectContaining({ offset: 20 })));
  });

  it('edits the text with a labelled field and saves it', async () => {
    mail.edit.mockResolvedValue({ data: {} });
    renderPanel([drafted]);
    fireEvent.click(await screen.findByRole('button', { name: 'Edit' }));
    const box = screen.getByLabelText(en.adminInbox.mail.editLabel) as HTMLTextAreaElement;
    expect(document.activeElement).toBe(box);
    fireEvent.change(box, { target: { value: 'New text' } });
    fireEvent.click(screen.getByRole('button', { name: en.adminInbox.mail.save }));
    await waitFor(() => expect(mail.edit).toHaveBeenCalledWith(1, 'New text'));
  });

  it('reject needs a reason', async () => {
    mail.reject.mockResolvedValue({ data: {} });
    renderPanel([drafted]);
    fireEvent.click(await screen.findByRole('button', { name: 'Reject' }));
    const confirm = screen.getByRole('button', { name: en.adminInbox.mail.confirmReject }) as HTMLButtonElement;
    expect(confirm.disabled).toBe(true);
    fireEvent.change(screen.getByLabelText(en.adminInbox.mail.reasonLabel), { target: { value: 'Wrong course' } });
    fireEvent.click(confirm);
    await waitFor(() => expect(mail.reject).toHaveBeenCalledWith(1, 'Wrong course'));
  });

  it('assigns to me', async () => {
    mail.assign.mockResolvedValue({ data: {} });
    renderPanel([drafted]);
    fireEvent.click(await screen.findByRole('button', { name: en.adminInbox.mail.assignMe }));
    await waitFor(() => expect(mail.assign).toHaveBeenCalledWith(1, 9));
  });

  it('shows an alert when an action fails', async () => {
    mail.approve.mockRejectedValue(new Error('x'));
    renderPanel([drafted]);
    fireEvent.click(await screen.findByRole('button', { name: 'Approve' }));
    expect((await screen.findByRole('alert')).textContent).toBe(en.adminInbox.mail.actionFailed);
  });

  it('counts the SLA down and shows overdue', () => {
    const now = Date.parse('2026-12-17T12:00:00Z');
    expect(slaParts('2026-12-17T14:30:00Z', now)).toEqual({ overdue: false, hours: 2, minutes: 30 });
    expect(slaParts('2026-12-17T11:00:00Z', now)).toEqual({ overdue: true, hours: 1, minutes: 0 });
  });
});

describe('c6-fix1 strings', () => {
  const flat = (o: unknown, p = ''): Record<string, string> =>
    Object.entries(o as Record<string, unknown>).reduce((acc, [k, v]) =>
      typeof v === 'object' && v ? { ...acc, ...flat(v, `${p}${k}.`) } : { ...acc, [`${p}${k}`]: String(v) }, {});
  it('English and Arabic have the same keys, Arabic is not a copy of English', () => {
    const e = flat(fixEn);
    const a = flat(fixAr);
    expect(Object.keys(a).sort()).toEqual(Object.keys(e).sort());
    for (const k of Object.keys(a)) {
      expect(a[k].length).toBeGreaterThan(0);
      expect(a[k]).not.toBe(e[k]);
    }
  });
});

describe('mail strings', () => {
  const keys = (o: unknown, p = ''): string[] =>
    Object.entries(o as Record<string, unknown>).flatMap(([k, v]) =>
      typeof v === 'object' && v ? keys(v, `${p}${k}.`) : [`${p}${k}`]);
  it('English and Arabic have the same keys and no empty text', () => {
    expect(keys(ar.adminInbox.mail).sort()).toEqual(keys(en.adminInbox.mail).sort());
    for (const k of keys(ar.adminInbox.mail)) {
      const v = k.split('.').reduce<unknown>((c, p) => (c as Record<string, unknown>)[p], ar.adminInbox.mail);
      expect(String(v).length).toBeGreaterThan(0);
    }
  });
});
