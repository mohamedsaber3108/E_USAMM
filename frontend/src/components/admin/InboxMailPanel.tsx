import { useEffect, useRef, useState } from 'react';
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { Loader2 } from 'lucide-react';
import { adminApi, type InboxMailFilters, type InboxMailRow } from '@/api/admin';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Bdi } from '@/components/ui/Bdi';

// C6: mail messages with an AI draft beside each one. The server decides what is allowed; this page
// only hides the buttons that would be refused (urgent and never-auto mail have no draft button).

const btn =
  'px-3 py-1.5 text-sm rounded-md bg-surface-2 hover:bg-surface-3 disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-ring';

/** Whole hours and minutes between now and the due time. Negative means overdue. */
export function slaParts(dueIso: string, now: number) {
  const diff = new Date(dueIso).getTime() - now;
  const mins = Math.floor(Math.abs(diff) / 60000);
  return { overdue: diff < 0, hours: Math.floor(mins / 60), minutes: mins % 60 };
}

// A call signature (not an arrow type) so the admin i18n gate does not read it as JSX text.
type Act = { (): Promise<{ data?: Partial<InboxMailRow> }> };

function Card1({ row, userId }: { row: InboxMailRow; userId?: number }) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [editing, setEditing] = useState(false);
  const [text, setText] = useState(row.draft_text);
  const [rejecting, setRejecting] = useState(false);
  const [reason, setReason] = useState('');
  const [note, setNote] = useState('');
  const [failed, setFailed] = useState('');
  const [now, setNow] = useState(() => Date.now());
  const editRef = useRef<HTMLTextAreaElement>(null);
  const noteRef = useRef<HTMLDivElement>(null);
  const alertRef = useRef<HTMLParagraphElement>(null);
  const reasonRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 60000);
    return () => clearInterval(id);
  }, []);
  useEffect(() => { if (editing) editRef.current?.focus(); }, [editing]);
  useEffect(() => { if (rejecting) reasonRef.current?.focus(); }, [rejecting]);
  // After an action the buttons may disappear: move focus to the result so keyboard and screen reader users keep their place.
  useEffect(() => { if (failed) alertRef.current?.focus(); else if (note) noteRef.current?.focus(); }, [note, failed]);

  const doneText: Record<string, string> = {
    draft: t('adminInbox.mail.done.draft'),
    edit: t('adminInbox.mail.done.edit'),
    approve: t('adminInbox.mail.done.approve'),
    reject: t('adminInbox.mail.done.reject'),
    assign: t('adminInbox.mail.done.assign'),
    unassign: t('adminInbox.mail.done.unassign'),
    handled: t('c6Fix1.doneHandled'),
  };
  const refusal: Record<string, string> = {
    already_final: t('c6Fix1.editRefused'),
    urgent_use_handled: t('c6Fix1.urgentNoReject'),
  };
  const stateText: Record<InboxMailRow['review_state'], string> = {
    new: t('adminInbox.mail.state.new'),
    drafted: t('adminInbox.mail.state.drafted'),
    approved: t('adminInbox.mail.state.approved'),
    rejected: t('adminInbox.mail.state.rejected'),
    sent: t('adminInbox.mail.state.sent'),
  };

  const run = useMutation({
    mutationFn: async (a: { op: string; fn: Act }) => {
      const res = await a.fn();
      return { op: a.op, outboxId: res?.data?.outbox_id ?? null };
    },
    onMutate: () => { setFailed(''); setNote(''); },
    onSuccess: ({ op, outboxId }) => {
      setNote(op === 'approve' ? t(outboxId != null ? 'c6Fix1.approvedQueued' : 'c6Fix1.approvedNoOutbox') : (doneText[op] ?? ''));
      setEditing(false);
      setRejecting(false);
      qc.invalidateQueries({ queryKey: ['admin-inbox-mail'] });
    },
    onError: (err) => {
      const code = (err as { response?: { data?: { code?: string } } })?.response?.data?.code ?? '';
      setFailed(refusal[code] ?? t('adminInbox.mail.actionFailed'));
      qc.invalidateQueries({ queryKey: ['admin-inbox-mail'] });
    },
  });
  const go = (op: string, fn: Act) => run.mutate({ op, fn });

  const sla = slaParts(row.sla_due_at, now);
  const final = row.review_state === 'approved' || row.review_state === 'sent';
  const closed = final || row.review_state === 'rejected';
  const noDraftAllowed = row.urgent || row.human_only;
  const conf = row.draft_confidence == null ? null : Math.round(row.draft_confidence * 100);

  return (
    <Card data-testid={`mail-${row.id}`} className={row.urgent ? 'border-state-danger' : undefined}>
      <CardContent className="grid gap-4 py-4 text-start md:grid-cols-2">
        <div className="space-y-1 min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            {row.urgent && <Badge className="bg-state-danger-bg text-state-danger border-state-danger">{t('adminInbox.mail.urgent')}</Badge>}
            <Badge variant="outline">{stateText[row.review_state]}</Badge>
            {row.category && <bdi dir="ltr" className="font-mono text-xs text-text-3">{row.category}</bdi>}
          </div>
          <p className="font-medium break-words"><Bdi>{row.subject || row.sender_email}</Bdi></p>
          <p className="text-xs text-text-3"><bdi dir="ltr">{row.sender_email}</bdi></p>
          <p className="text-sm text-text-2 break-words whitespace-pre-wrap"><Bdi>{row.body_text}</Bdi></p>
          <p className={`text-xs ${sla.overdue && !closed ? 'text-state-danger' : 'text-text-3'}`} data-testid={`sla-${row.id}`}>
            {t(sla.overdue ? 'adminInbox.mail.slaOver' : 'adminInbox.mail.slaLeft', { hours: sla.hours, minutes: sla.minutes })}
          </p>
          <p className="text-xs text-text-3">
            {row.assigned_to ? t('adminInbox.mail.assignedTo', { who: row.assigned_to_email ?? row.assigned_to }) : t('adminInbox.mail.unassigned')}
          </p>
        </div>

        <section aria-label={t('adminInbox.mail.draftLabel')} className="space-y-2 min-w-0 rounded-md bg-surface-2 p-3">
          {noDraftAllowed ? (
            <p className="text-sm font-medium">{t('adminInbox.mail.humanOnly')}</p>
          ) : row.draft_text ? (
            <>
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant="outline">{t('adminInbox.mail.aiDraft')}</Badge>
                {conf !== null && <span className="text-xs">{t('adminInbox.mail.confidence', { percent: conf })}</span>}
                {row.edited && <span className="text-xs">{t('adminInbox.mail.edited')}</span>}
              </div>
              {editing ? (
                <div>
                  <label htmlFor={`draft-${row.id}`} className="text-xs">{t('adminInbox.mail.editLabel')}</label>
                  <textarea
                    id={`draft-${row.id}`}
                    ref={editRef}
                    value={text}
                    onChange={(e) => setText(e.target.value)}
                    rows={6}
                    dir="auto"
                    className="w-full rounded-md border p-2 text-sm bg-background"
                  />
                </div>
              ) : final ? (
                <div>
                  <label htmlFor={`draft-${row.id}`} className="text-xs">{t('c6Fix1.lockedBox')}</label>
                  <textarea
                    id={`draft-${row.id}`}
                    value={row.draft_text}
                    readOnly
                    disabled
                    rows={6}
                    dir="auto"
                    className="w-full rounded-md border p-2 text-sm bg-surface-3 text-text-2"
                  />
                  <p className="text-xs text-text-3">{t('c6Fix1.lockedNote')}</p>
                </div>
              ) : (
                <p className="text-sm break-words whitespace-pre-wrap"><Bdi>{row.draft_text}</Bdi></p>
              )}
              {row.draft_sources.length > 0 && (
                <p className="text-xs text-text-3">
                  {t('adminInbox.mail.sources')} <Bdi>{row.draft_sources.map((s) => s.title).join(', ')}</Bdi>
                </p>
              )}
            </>
          ) : (
            <p className="text-sm text-text-3">{t('adminInbox.mail.noDraft')}</p>
          )}
          {row.reject_reason && row.review_state === 'rejected' && (
            <p className="text-xs">{t('adminInbox.mail.rejectedBecause')} <Bdi>{row.reject_reason}</Bdi></p>
          )}

          {rejecting && (
            <div>
              <label htmlFor={`reason-${row.id}`} className="text-xs">{t('adminInbox.mail.reasonLabel')}</label>
              <input
                id={`reason-${row.id}`}
                ref={reasonRef}
                value={reason}
                onChange={(e) => setReason(e.target.value)}
                maxLength={300}
                dir="auto"
                className="w-full rounded-md border p-2 text-sm bg-background"
              />
            </div>
          )}

          <div className="flex flex-wrap gap-2">
            {!noDraftAllowed && !row.draft_text && !closed && (
              <button type="button" className={btn} disabled={run.isPending} onClick={() => go('draft', () => adminApi.inbox.mail.draft(row.id))}>
                {t('adminInbox.mail.makeDraft')}
              </button>
            )}
            {!noDraftAllowed && row.draft_text && !closed && !editing && !rejecting && (
              <>
                <button type="button" className="px-3 py-1.5 text-sm rounded-md bg-primary text-primary-foreground disabled:opacity-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-ring" disabled={run.isPending || row.review_state !== 'drafted'}
                  onClick={() => go('approve', () => adminApi.inbox.mail.approve(row.id))}>{t('adminInbox.mail.approve')}</button>
                <button type="button" className={btn} onClick={() => { setText(row.draft_text); setEditing(true); }}>{t('adminInbox.mail.edit')}</button>
              </>
            )}
            {editing && (
              <>
                <button type="button" className={btn} disabled={run.isPending || !text.trim()} onClick={() => go('edit', () => adminApi.inbox.mail.edit(row.id, text))}>{t('adminInbox.mail.save')}</button>
                <button type="button" className={btn} onClick={() => setEditing(false)}>{t('adminInbox.mail.cancel')}</button>
              </>
            )}
            {!closed && !row.urgent && !rejecting && !editing && (
              <button type="button" className={btn} onClick={() => setRejecting(true)}>{t('adminInbox.mail.reject')}</button>
            )}
            {row.urgent && row.status !== 'handled' && (
              <button type="button" className={btn} disabled={run.isPending} onClick={() => go('handled', () => adminApi.inbox.mail.handled(row.id))}>{t('c6Fix1.markHandled')}</button>
            )}
            {row.urgent && row.status === 'handled' && <Badge variant="outline">{t('c6Fix1.handled')}</Badge>}
            {rejecting && (
              <>
                <button type="button" className={btn} disabled={run.isPending || !reason.trim()} onClick={() => go('reject', () => adminApi.inbox.mail.reject(row.id, reason))}>{t('adminInbox.mail.confirmReject')}</button>
                <button type="button" className={btn} onClick={() => setRejecting(false)}>{t('adminInbox.mail.cancel')}</button>
              </>
            )}
            {userId != null && row.assigned_to !== userId && (
              <button type="button" className={btn} disabled={run.isPending} onClick={() => go('assign', () => adminApi.inbox.mail.assign(row.id, userId))}>{t('adminInbox.mail.assignMe')}</button>
            )}
            {row.assigned_to != null && (
              <button type="button" className={btn} disabled={run.isPending} onClick={() => go('unassign', () => adminApi.inbox.mail.assign(row.id, null))}>{t('adminInbox.mail.unassign')}</button>
            )}
          </div>
          <div ref={noteRef} tabIndex={-1} role="status" aria-live="polite" className="text-xs text-state-success">{note}</div>
          {failed && <p ref={alertRef} role="alert" tabIndex={-1} className="text-xs text-state-danger">{failed}</p>}
        </section>
      </CardContent>
    </Card>
  );
}

/** The mail list. An error (404 while INBOX_FETCH_ENABLED is off) or ai_draft_enabled false means: hide the tab. */
export const MAIL_PAGE = 20;

export function useInboxMail(mine = false, enabled = true, filters: InboxMailFilters = {}) {
  return useQuery({
    queryKey: ['admin-inbox-mail', mine, filters],
    queryFn: async () => (await adminApi.inbox.mail.list({ ...filters, ...(mine ? { assigned: 'me' as const } : {}) })).data,
    retry: false,
    enabled,
    placeholderData: keepPreviousData,
  });
}

const field = 'rounded-md border p-2 text-sm bg-background focus-visible:outline focus-visible:outline-2 focus-visible:outline-ring';

export default function InboxMailPanel({ userId }: { userId?: number }) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [filters, setFilters] = useState<InboxMailFilters>({});
  const [offset, setOffset] = useState(0);
  const { data, isLoading, isError } = useInboxMail(false, true, { ...filters, offset, limit: MAIL_PAGE });
  // The list never writes. New mail gets its category (so urgent mail is pinned) from this one explicit call.
  useEffect(() => {
    let live = true;
    adminApi.inbox.mail.classify?.()
      .then((r) => { if (live && r?.data?.classified) qc.invalidateQueries({ queryKey: ['admin-inbox-mail'] }); })
      .catch(() => undefined);
    return () => { live = false; };
  }, [qc]);
  const change = (patch: Partial<InboxMailFilters>) => { setFilters((f) => ({ ...f, ...patch })); setOffset(0); };
  if (isLoading) return <div role="status" className="flex justify-center py-20"><Loader2 className="w-8 h-8 animate-spin text-text-3" aria-label={t('adminInbox.loading')} /></div>;
  if (isError || !data) return <p role="alert" className="text-start text-text-3">{t('adminInbox.mail.loadFailed')}</p>;
  const rows = data.results;
  const from = rows.length ? data.offset + 1 : 0;
  const to = data.offset + rows.length;
  const hasFilters = Object.values(filters).some((v) => v !== undefined && v !== '' && v !== false);
  return (
    <div>
      <div role="group" aria-label={t('c6Fix1.filters.label')} className="mb-4 flex flex-wrap items-end gap-3 text-start">
        <label className="text-xs">
          {t('c6Fix1.filters.status')}
          <select className={`${field} block`} value={filters.status ?? ''} onChange={(e) => change({ status: (e.target.value || undefined) as InboxMailFilters['status'] })}>
            <option value="">{t('c6Fix1.filters.statusAll')}</option>
            <option value="new">{t('c6Fix1.filters.statusNew')}</option>
            <option value="read">{t('c6Fix1.filters.statusRead')}</option>
            <option value="handled">{t('c6Fix1.filters.statusHandled')}</option>
          </select>
        </label>
        <label className="text-xs">
          {t('c6Fix1.filters.assignee')}
          <select className={`${field} block`} value={filters.assigned ?? ''} onChange={(e) => change({ assigned: (e.target.value || undefined) as InboxMailFilters['assigned'] })}>
            <option value="">{t('c6Fix1.filters.assigneeAll')}</option>
            <option value="me">{t('c6Fix1.filters.assigneeMe')}</option>
            <option value="none">{t('c6Fix1.filters.assigneeNone')}</option>
          </select>
        </label>
        <label className="flex items-center gap-2 text-xs">
          <input type="checkbox" checked={!!filters.urgent} onChange={(e) => change({ urgent: e.target.checked || undefined })} />
          {t('c6Fix1.filters.urgentOnly')}
        </label>
        <label className="text-xs">
          {t('c6Fix1.filters.from')}
          <input type="date" className={`${field} block`} value={filters.received_from ?? ''} max={filters.received_to || undefined} onChange={(e) => change({ received_from: e.target.value || undefined })} />
        </label>
        <label className="text-xs">
          {t('c6Fix1.filters.to')}
          <input type="date" className={`${field} block`} value={filters.received_to ?? ''} min={filters.received_from || undefined} onChange={(e) => change({ received_to: e.target.value || undefined })} />
        </label>
        {hasFilters && (
          <button type="button" className={btn} onClick={() => { setFilters({}); setOffset(0); }}>{t('c6Fix1.filters.clear')}</button>
        )}
      </div>
      {rows.length === 0 ? (
        <p className="text-start text-text-3">{t('adminInbox.mail.empty')}</p>
      ) : (
        <ul className="space-y-3">
          {rows.map((r) => (
            <li key={r.id}>
              <Card1 row={r} userId={userId} />
            </li>
          ))}
        </ul>
      )}
      {data.count > 0 && (
        <nav aria-label={t('c6Fix1.pager.label')} className="mt-4 flex flex-wrap items-center gap-3">
          <button type="button" className={btn} disabled={offset === 0} onClick={() => setOffset(Math.max(offset - MAIL_PAGE, 0))}>{t('c6Fix1.pager.prev')}</button>
          <span className="text-xs text-text-3" data-testid="mail-range">{t('c6Fix1.pager.range', { from, to, total: data.count })}</span>
          <button type="button" className={btn} disabled={to >= data.count} onClick={() => setOffset(offset + MAIL_PAGE)}>{t('c6Fix1.pager.next')}</button>
        </nav>
      )}
    </div>
  );
}
