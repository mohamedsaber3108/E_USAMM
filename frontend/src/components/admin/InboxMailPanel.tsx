import { useEffect, useRef, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { Loader2 } from 'lucide-react';
import { adminApi, type InboxMailRow } from '@/api/admin';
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

function Card1({ row, userId }: { row: InboxMailRow; userId?: number }) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [editing, setEditing] = useState(false);
  const [text, setText] = useState(row.draft_text);
  const [rejecting, setRejecting] = useState(false);
  const [reason, setReason] = useState('');
  const [note, setNote] = useState('');
  const [failed, setFailed] = useState(false);
  const [now, setNow] = useState(() => Date.now());
  const editRef = useRef<HTMLTextAreaElement>(null);
  const reasonRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 60000);
    return () => clearInterval(id);
  }, []);
  useEffect(() => { if (editing) editRef.current?.focus(); }, [editing]);
  useEffect(() => { if (rejecting) reasonRef.current?.focus(); }, [rejecting]);

  const doneText: Record<string, string> = {
    draft: t('adminInbox.mail.done.draft'),
    edit: t('adminInbox.mail.done.edit'),
    approve: t('adminInbox.mail.done.approve'),
    reject: t('adminInbox.mail.done.reject'),
    assign: t('adminInbox.mail.done.assign'),
    unassign: t('adminInbox.mail.done.unassign'),
  };
  const stateText: Record<InboxMailRow['review_state'], string> = {
    new: t('adminInbox.mail.state.new'),
    drafted: t('adminInbox.mail.state.drafted'),
    approved: t('adminInbox.mail.state.approved'),
    rejected: t('adminInbox.mail.state.rejected'),
    sent: t('adminInbox.mail.state.sent'),
  };

  const run = useMutation({
    mutationFn: async (a: { op: string; fn: () => unknown }) => { await a.fn(); return a.op; },
    onMutate: () => { setFailed(false); setNote(''); },
    onSuccess: (op) => {
      setNote(doneText[op] ?? '');
      setEditing(false);
      setRejecting(false);
      qc.invalidateQueries({ queryKey: ['admin-inbox-mail'] });
    },
    onError: () => setFailed(true),
  });
  const go = (op: string, fn: () => unknown) => run.mutate({ op, fn });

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
            {!closed && !rejecting && !editing && (
              <button type="button" className={btn} onClick={() => setRejecting(true)}>{t('adminInbox.mail.reject')}</button>
            )}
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
          <div role="status" aria-live="polite" className="text-xs text-state-success">{note}</div>
          {failed && <p role="alert" className="text-xs text-state-danger">{t('adminInbox.mail.actionFailed')}</p>}
        </section>
      </CardContent>
    </Card>
  );
}

/** The mail list. An error (404 while INBOX_FETCH_ENABLED is off) or ai_draft_enabled false means: hide the tab. */
export function useInboxMail(mine = false, enabled = true) {
  return useQuery({
    queryKey: ['admin-inbox-mail', mine],
    queryFn: async () => (await adminApi.inbox.mail.list(mine ? { assigned: 'me' } : {})).data,
    retry: false,
    enabled,
  });
}

export default function InboxMailPanel({ userId }: { userId?: number }) {
  const { t } = useTranslation();
  const [mine, setMine] = useState(false);
  const { data, isLoading, isError } = useInboxMail(mine);
  if (isLoading) return <div role="status" className="flex justify-center py-20"><Loader2 className="w-8 h-8 animate-spin text-text-3" aria-label={t('adminInbox.loading')} /></div>;
  if (isError || !data) return <p role="alert" className="text-start text-text-3">{t('adminInbox.mail.loadFailed')}</p>;
  const rows = data.results;
  return (
    <div>
      <button type="button" aria-pressed={mine} className={`${btn} mb-4`} onClick={() => setMine(!mine)}>{t('adminInbox.mail.onlyMine')}</button>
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
    </div>
  );
}
