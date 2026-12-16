import { useEffect, useId, useRef, useState, type FormEvent, type ReactNode } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import type { TFunction } from 'i18next';
import { toast } from 'sonner';
import SEO from '@/components/SEO';
import client from '@/api/client';
import { mailboxApi } from '@/api';
import { useAuth } from '@/contexts/AuthContext';

// Email campaigns (P20 C4, WG-5). Staff only. Every campaign API answers 404 while
// EMAIL_CAMPAIGNS_ENABLED is off (the sidebar entry uses the OPS_CAMPAIGNS_ENABLED module flag), and 403 when the staff user lacks ops.campaigns.manage,
// .approve or .send. This page never sends mail by itself: "Start send" is offered only for a
// campaign a DIFFERENT staff user approved, and the server still stores each mail in the outbox,
// where the mail settings and the outbox approval path decide what leaves. Mode "auto" is not offered.
// shortcut: the template is a typed key because no template list API exists; the server rejects an unknown key.
// shortcut: the list shows the newest 100 campaigns (server limit), no paging.

interface Campaign {
  id: number;
  name: string;
  segment: number | null;
  template_key: string;
  category: string;
  mailbox: number | null;
  send_mode: string;
  status: string;
  created_by: number | null;
  approved_by: number | null;
  approved_at: string | null;
  started_at: string | null;
  send_at: string | null;
  timezone: string;
  quiet_hours_enabled: boolean;
  created_at: string;
}
interface Report {
  campaign: number;
  status: string;
  total: number;
  sent: number;
  failed: number;
  bounced: number;
  unsubscribed: number;
  queued: number;
  pending: number;
  suppressed: number;
  skipped: number;
  blocked: number;
}
interface SegmentsData {
  results: { id: number; name: string; invalid: boolean }[];
}
interface FormValues {
  name: string;
  segment_id: string;
  template_key: string;
  mailbox_id: string;
  send_mode: string;
  send_at: string; // datetime-local text, local time
  timezone: string;
  quiet_hours_enabled: boolean;
}

const BASE = '/notifications/admin/campaigns/';
const KEY = ['admin-campaigns'];
const MODES = ['draft', 'approve_each', 'approve_batch'];
const STATUSES = ['draft', 'pending_approval', 'approved', 'scheduled', 'sending', 'paused', 'completed', 'cancelled', 'failed'];
const REPORT_FIELDS = ['total', 'sent', 'failed', 'bounced', 'unsubscribed', 'queued', 'pending', 'suppressed', 'skipped', 'blocked'] as const;
const CANCELLABLE = ['draft', 'pending_approval', 'approved', 'scheduled', 'sending', 'paused'];
// shortcut: the preview API sends no min group, so this copies the WG-2 default (5); use its min_group if the API adds it.
const MIN_GROUP = 5;
// Static t() calls only: the admin i18n gate (G2) rejects keys built at run time.
function labelMaps(t: TFunction) {
  const mode: Record<string, string> = {
    draft: t('adminCampaigns.mode_draft'),
    approve_each: t('adminCampaigns.mode_approve_each'),
    approve_batch: t('adminCampaigns.mode_approve_batch'),
  };
  const status: Record<string, string> = {
    draft: t('adminCampaigns.status_draft'),
    pending_approval: t('adminCampaigns.status_pending_approval'),
    approved: t('adminCampaigns.status_approved'),
    scheduled: t('adminCampaigns.status_scheduled'),
    sending: t('adminCampaigns.status_sending'),
    paused: t('adminCampaigns.status_paused'),
    completed: t('adminCampaigns.status_completed'),
    cancelled: t('adminCampaigns.status_cancelled'),
    failed: t('adminCampaigns.status_failed'),
  };
  const done: Record<string, string> = {
    submit: t('adminCampaigns.done_submit'),
    approve: t('adminCampaigns.done_approve'),
    cancel: t('adminCampaigns.done_cancel'),
    'send-next-batch': t('adminCampaigns.done_send_next_batch'),
  };
  const report: Record<(typeof REPORT_FIELDS)[number], string> = {
    total: t('adminCampaigns.r_total'),
    sent: t('adminCampaigns.r_sent'),
    failed: t('adminCampaigns.r_failed'),
    bounced: t('adminCampaigns.r_bounced'),
    unsubscribed: t('adminCampaigns.r_unsubscribed'),
    queued: t('adminCampaigns.r_queued'),
    pending: t('adminCampaigns.r_pending'),
    suppressed: t('adminCampaigns.r_suppressed'),
    skipped: t('adminCampaigns.r_skipped'),
    blocked: t('adminCampaigns.r_blocked'),
  };
  return { mode, status, done, report };
}
const focusOnMount = (el: HTMLElement | null) => el?.focus();
const statusOf = (e: unknown) => (e as { response?: { status?: number } } | null)?.response?.status;
const inputCls = 'w-full rounded-md border border-gray-300 dark:border-gray-600 bg-transparent px-3 py-2 text-sm';
const btnCls = 'rounded-md border border-gray-300 dark:border-gray-600 px-3 py-2 text-sm font-medium disabled:opacity-50';

const pad = (n: number) => String(n).padStart(2, '0');
function toLocalInput(iso: string | null) {
  if (!iso) return '';
  const d = new Date(iso);
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}
const toIso = (v: string) => (v ? new Date(v).toISOString() : null);

function initialValues(c?: Campaign): FormValues {
  return {
    name: c?.name ?? '',
    segment_id: c?.segment ? String(c.segment) : '',
    template_key: c?.template_key ?? '',
    mailbox_id: c?.mailbox ? String(c.mailbox) : '',
    send_mode: c?.send_mode ?? 'draft',
    send_at: toLocalInput(c?.send_at ?? null),
    timezone: c?.timezone ?? 'Africa/Cairo',
    quiet_hours_enabled: c?.quiet_hours_enabled ?? true,
  };
}

function bodyOf(v: FormValues) {
  return {
    name: v.name.trim(),
    segment_id: v.segment_id || null,
    template_key: v.template_key.trim(),
    mailbox_id: v.mailbox_id || null,
    send_mode: v.send_mode,
    send_at: toIso(v.send_at),
    timezone: v.timezone.trim() || 'Africa/Cairo',
    quiet_hours_enabled: v.quiet_hours_enabled,
  };
}

interface FormCtx {
  segOptions: { id: number; name: string; invalid: boolean }[];
  boxOptions: { id: number; name: string; display_name: string }[];
  segmentsError: boolean;
  mailboxesError: boolean;
  busy: boolean;
}

// Module level on purpose: a component defined inside the page would remount on every render and lose typed text.
function CampaignForm({ initial, submitLabel, onSubmit, ctx }: { initial: FormValues; submitLabel: string; onSubmit: (v: FormValues) => void; ctx: FormCtx }) {
  const { t } = useTranslation();
  const labels = labelMaps(t);
  const [v, setV] = useState<FormValues>(initial);
  const set = <K extends keyof FormValues>(k: K, val: FormValues[K]) => setV((p) => ({ ...p, [k]: val }));
  const uid = useId();
  const submit = (e: FormEvent) => {
    e.preventDefault();
    onSubmit(v);
  };
  return (
    <form onSubmit={submit} className="grid gap-3 sm:grid-cols-2" aria-label={submitLabel}>
      <label className="text-sm">
        {t('adminCampaigns.fName')}
        <input className={inputCls} value={v.name} maxLength={120} required onChange={(e) => set('name', e.target.value)} />
      </label>
      <label className="text-sm">
        {t('adminCampaigns.fTemplate')}
        <input className={inputCls} dir="ltr" value={v.template_key} maxLength={60} required aria-describedby={`${uid}-tpl`} onChange={(e) => set('template_key', e.target.value)} />
        <span id={`${uid}-tpl`} className="block text-xs text-muted-foreground">{t('adminCampaigns.fTemplateHelp')}</span>
      </label>
      <label className="text-sm">
        {t('adminCampaigns.fSegment')}
        <select className={inputCls} value={v.segment_id} aria-describedby={`${uid}-seg`} onChange={(e) => set('segment_id', e.target.value)}>
          <option value="">{t('adminCampaigns.fNone')}</option>
          {ctx.segOptions.filter((s) => !s.invalid).map((s) => (
            <option key={s.id} value={s.id}>{s.name}</option>
          ))}
        </select>
        <span id={`${uid}-seg`} className="block text-xs text-muted-foreground">
          {ctx.segmentsError && `${t('adminCampaigns.segmentsUnavailable')} `}
          {!v.segment_id && t('adminCampaigns.segmentNoneNote')}
        </span>
      </label>
      <label className="text-sm">
        {t('adminCampaigns.fMailbox')}
        <select className={inputCls} value={v.mailbox_id} aria-describedby={`${uid}-box`} onChange={(e) => set('mailbox_id', e.target.value)}>
          <option value="">{t('adminCampaigns.fNone')}</option>
          {ctx.boxOptions.map((m) => (
            <option key={m.id} value={m.id}>{m.display_name || m.name}</option>
          ))}
        </select>
        <span id={`${uid}-box`} className="block text-xs text-muted-foreground">
          {ctx.mailboxesError && `${t('adminCampaigns.mailboxesUnavailable')} `}
          {!v.mailbox_id && t('adminCampaigns.mailboxNoneNote')}
        </span>
      </label>
      <label className="text-sm">
        {t('adminCampaigns.fMode')}
        <select className={inputCls} value={v.send_mode} onChange={(e) => set('send_mode', e.target.value)}>
          {MODES.map((m) => (
            <option key={m} value={m}>{labels.mode[m]}</option>
          ))}
        </select>
      </label>
      <label className="text-sm">
        {t('adminCampaigns.fSendAt')}
        <input type="datetime-local" className={inputCls} value={v.send_at} onChange={(e) => set('send_at', e.target.value)} />
      </label>
      <label className="text-sm">
        {t('adminCampaigns.fTimezone')}
        <input className={inputCls} dir="ltr" value={v.timezone} onChange={(e) => set('timezone', e.target.value)} />
      </label>
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" checked={v.quiet_hours_enabled} onChange={(e) => set('quiet_hours_enabled', e.target.checked)} />
        {t('adminCampaigns.fQuiet')}
      </label>
      <div className="sm:col-span-2">
        <button type="submit" className={btnCls} disabled={ctx.busy}>{submitLabel}</button>
      </div>
    </form>
  );
}

export default function AdminCampaigns() {
  const { t, i18n } = useTranslation();
  const labels = labelMaps(t);
  const { user } = useAuth();
  const qc = useQueryClient();
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [confirmCancel, setConfirmCancel] = useState(false);
  const [confirmSend, setConfirmSend] = useState(false);
  const [newCount, setNewCount] = useState(0); // keys the new-campaign form, so it resets after every create
  const detailHeading = useRef<HTMLHeadingElement>(null);
  const [recipients, setRecipients] = useState<Record<number, number>>({});
  const [sendForm, setSendForm] = useState<{ id: number; v: FormValues } | null>(null);
  const nf = new Intl.NumberFormat(i18n.language);
  const when = (iso: string | null) => (iso ? new Date(iso).toLocaleString(i18n.language) : '-');
  const ar = i18n.language?.startsWith('ar');

  const errText = (e: unknown) => {
    const d = (e as { response?: { data?: { detail_en?: string; detail_ar?: string } } } | null)?.response?.data;
    const own = ar ? d?.detail_ar : d?.detail_en;
    if (own) return own;
    const s = statusOf(e);
    if (s === 403) return t('adminCampaigns.err403');
    if (s === 429) return t('adminCampaigns.err429');
    if (s === 404) return t('adminCampaigns.off');
    return t('adminCampaigns.errGeneric');
  };

  const list = useQuery({ queryKey: KEY, queryFn: async () => (await client.get<{ results: Campaign[] }>(BASE)).data.results, retry: false });
  const segments = useQuery({
    queryKey: ['admin-campaign-segments'],
    queryFn: async () => (await client.get<SegmentsData>('/analytics/admin/segments/')).data.results,
    retry: false,
    enabled: list.isSuccess,
  });
  const mailboxes = useQuery({
    queryKey: ['admin-campaign-mailboxes'],
    queryFn: async () => (await mailboxApi.list()).data.results,
    retry: false,
    enabled: list.isSuccess,
  });

  const selected = list.data?.find((c) => c.id === selectedId) ?? null;
  const showReport = !!selected && selected.status !== 'draft';
  const report = useQuery({
    queryKey: ['admin-campaign-report', selectedId, selected?.status],
    queryFn: async () => (await client.get<Report>(`${BASE}${selectedId}/report/`)).data,
    enabled: showReport,
    retry: false,
  });

  // Move focus to the detail heading when a campaign opens, so keyboard and screen reader users land on it.
  useEffect(() => {
    if (selectedId !== null) detailHeading.current?.focus();
  }, [selectedId, selected !== null]);

  const refresh = () => {
    qc.invalidateQueries({ queryKey: KEY });
    qc.invalidateQueries({ queryKey: ['admin-campaign-report'] });
  };
  const done = (msg: string) => () => {
    toast.success(msg);
    refresh();
  };
  const fail = (e: unknown) => {
    toast.error(errText(e));
    refresh();
  };

  const create = useMutation({
    mutationFn: async (v: FormValues) => (await client.post<Campaign>(BASE, bodyOf(v))).data,
    onSuccess: (c) => {
      toast.success(t('adminCampaigns.created'));
      setNewCount((n) => n + 1);
      setSelectedId(c.id);
      refresh();
    },
    onError: fail,
  });
  const save = useMutation({
    mutationFn: async (a: { id: number; v: FormValues }) => (await client.patch<Campaign>(`${BASE}${a.id}/`, bodyOf(a.v))).data,
    onSuccess: done(t('adminCampaigns.saved')),
    onError: fail,
  });
  const preview = useMutation({
    mutationFn: async (id: number) => ({ id, n: (await client.get<{ recipients: number }>(`${BASE}${id}/preview/`)).data.recipients }),
    onSuccess: (r) => setRecipients((p) => ({ ...p, [r.id]: r.n })),
    onError: fail,
  });
  const testSend = useMutation({
    mutationFn: async (id: number) => (await client.post<{ status: string }>(`${BASE}${id}/test-send/`)).data,
    onSuccess: (r) => toast.success(t('adminCampaigns.testSent', { status: r.status })),
    onError: fail,
  });
  const act = useMutation({
    mutationFn: async (a: { id: number; verb: 'submit' | 'approve' | 'cancel' | 'send-next-batch' }) =>
      (await client.post(`${BASE}${a.id}/${a.verb}/`)).data,
    onSuccess: (_d, a) => {
      setConfirmCancel(false);
      done(labels.done[a.verb])();
    },
    onError: fail,
  });
  const send = useMutation({
    mutationFn: async (a: { id: number; v: FormValues }) => {
      const b = bodyOf(a.v);
      return (await client.post(`${BASE}${a.id}/send/`, { send_at: b.send_at, timezone: b.timezone, quiet_hours_enabled: b.quiet_hours_enabled })).data;
    },
    onSuccess: () => {
      setConfirmSend(false);
      done(t('adminCampaigns.done_send'))();
    },
    onError: fail,
  });

  const pageStatus = statusOf(list.error);
  const header = (
    <>
      <SEO title={t('adminCampaigns.title')} description={t('adminCampaigns.title')} url="/admin/ops/campaigns" />
      <h1 className="text-2xl font-bold">{t('adminCampaigns.title')}</h1>
      <p className="text-sm text-muted-foreground mb-4">{t('adminCampaigns.subtitle')}</p>
    </>
  );
  const wrap = (body: ReactNode) => (
    <div className="container mx-auto px-4 py-8 max-w-5xl" dir={i18n.dir()} data-testid="admin-campaigns">
      {header}
      {body}
    </div>
  );

  if (pageStatus === 404) return wrap(<p>{t('adminCampaigns.off')}</p>);
  if (pageStatus === 403 || pageStatus === 401) return wrap(<p>{t('adminCampaigns.forbidden')}</p>);
  if (list.isLoading) return wrap(<p>{t('adminCampaigns.loading')}</p>);
  if (list.isError) return wrap(<p role="alert">{t('adminCampaigns.loadError')}</p>);

  const segOptions = segments.data ?? [];
  const boxOptions = (mailboxes.data ?? []).filter((m) => m.is_active);
  const busy = create.isPending || save.isPending || act.isPending || send.isPending || testSend.isPending;
  const ctx: FormCtx = { segOptions, boxOptions, segmentsError: segments.isError, mailboxesError: mailboxes.isError, busy };

  const c = selected;
  const isCreator = !!c && !!user && c.created_by === user.id;
  const approvedByOther = !!c && c.approved_by !== null && c.approved_by !== c.created_by;
  const scheduleDue = !!c && c.status === 'scheduled' && (!c.send_at || new Date(c.send_at).getTime() <= Date.now());
  const statusLabel = (s: string) => (STATUSES.includes(s) ? labels.status[s] : s);
  const recipientsText = (id: number) =>
    recipients[id] < MIN_GROUP ? t('adminCampaigns.recipientsHidden', { count: MIN_GROUP }) : t('adminCampaigns.recipients', { n: nf.format(recipients[id]) });
  const sendValues = c && sendForm?.id === c.id ? sendForm.v : c ? initialValues(c) : null;

  return wrap(
    <div className="space-y-8">
      <section aria-labelledby="camp-list-title">
        <h2 id="camp-list-title" className="text-lg font-semibold mb-2">{t('adminCampaigns.listTitle')}</h2>
        {list.data && list.data.length === 0 && <p>{t('adminCampaigns.empty')}</p>}
        {list.data && list.data.length > 0 && (
          <ul className="space-y-2">
            {list.data.map((row) => (
              <li key={row.id} className="flex flex-wrap items-center gap-3 text-sm" data-testid={`campaign-${row.id}`}>
                <span className="font-medium">{row.name}</span>
                <span className="rounded-full bg-gray-100 dark:bg-gray-800 px-2 py-0.5 text-xs">{statusLabel(row.status)}</span>
                <span className="text-xs text-muted-foreground">{labels.mode[MODES.includes(row.send_mode) ? row.send_mode : 'draft']}</span>
                <button type="button" className={btnCls} onClick={() => { setSelectedId(row.id); setConfirmCancel(false); setConfirmSend(false); }}>
                  {t('adminCampaigns.open', { name: row.name })}
                </button>
              </li>
            ))}
          </ul>
        )}
      </section>

      {c && (
        <section aria-labelledby="camp-detail-title" data-testid="campaign-detail" className="space-y-4 rounded-lg border border-gray-200 dark:border-gray-700 p-4">
          <h2 id="camp-detail-title" ref={detailHeading} tabIndex={-1} className="text-lg font-semibold">{c.name}</h2>
          <dl className="grid gap-2 sm:grid-cols-3 text-sm">
            <div><dt className="text-gray-500">{t('adminCampaigns.fStatus')}</dt><dd data-testid="campaign-status">{statusLabel(c.status)}</dd></div>
            <div><dt className="text-gray-500">{t('adminCampaigns.fMode')}</dt><dd>{labels.mode[MODES.includes(c.send_mode) ? c.send_mode : 'draft']}</dd></div>
            <div><dt className="text-gray-500">{t('adminCampaigns.fTemplate')}</dt><dd dir="ltr">{c.template_key}</dd></div>
            <div><dt className="text-gray-500">{t('adminCampaigns.fSendAt')}</dt><dd>{when(c.send_at)}</dd></div>
            <div><dt className="text-gray-500">{t('adminCampaigns.fTimezone')}</dt><dd dir="ltr">{c.timezone}</dd></div>
            <div><dt className="text-gray-500">{t('adminCampaigns.approvedAt')}</dt><dd>{c.approved_by ? when(c.approved_at) : t('adminCampaigns.notApproved')}</dd></div>
          </dl>

          {c.status === 'draft' && (
            <CampaignForm ctx={ctx} key={`edit-${c.id}-${c.name}-${c.template_key}`} initial={initialValues(c)} submitLabel={t('adminCampaigns.save')} onSubmit={(v) => save.mutate({ id: c.id, v })} />
          )}

          <div className="flex flex-wrap items-center gap-2">
            {c.status !== 'completed' && c.status !== 'cancelled' && c.status !== 'failed' && (
              <>
                <button type="button" className={btnCls} disabled={busy || preview.isPending} onClick={() => preview.mutate(c.id)}>{t('adminCampaigns.countRecipients')}</button>
                <button type="button" className={btnCls} disabled={busy} onClick={() => testSend.mutate(c.id)}>{t('adminCampaigns.testSend')}</button>
              </>
            )}
            {recipients[c.id] !== undefined && <span role="status" className="text-sm">{recipientsText(c.id)}</span>}
          </div>
          {c.status !== 'completed' && c.status !== 'cancelled' && c.status !== 'failed' && <p className="text-xs text-muted-foreground">{t('adminCampaigns.testNote')}</p>}

          {c.status === 'draft' && (
            <div>
              <button type="button" className={btnCls} disabled={busy || c.segment === null} onClick={() => act.mutate({ id: c.id, verb: 'submit' })}>{t('adminCampaigns.submit')}</button>
              {c.send_mode === 'draft' && <p className="text-xs text-muted-foreground mt-1">{t('adminCampaigns.draftModeNote')}</p>}
            </div>
          )}

          {c.status === 'pending_approval' && (
            <div>
              {isCreator ? (
                <p className="text-sm" data-testid="self-approval-note">{t('adminCampaigns.selfApproval')}</p>
              ) : (
                <button type="button" className={btnCls} disabled={busy} onClick={() => act.mutate({ id: c.id, verb: 'approve' })}>{t('adminCampaigns.approve')}</button>
              )}
            </div>
          )}

          {c.status === 'approved' && sendValues && (
            <div className="space-y-2">
              {c.send_mode === 'draft' ? (
                <p className="text-sm" data-testid="draft-mode-blocked">{t('adminCampaigns.draftModeNote')}</p>
              ) : !approvedByOther ? (
                <p className="text-sm">{t('adminCampaigns.needsOtherApprover')}</p>
              ) : (
                <>
                  <p className="text-sm">{t('adminCampaigns.scheduleHint')}</p>
                  <div className="grid gap-3 sm:grid-cols-3">
                    <label className="text-sm">
                      {t('adminCampaigns.fSendAt')}
                      <input type="datetime-local" className={inputCls} value={sendValues.send_at} onChange={(e) => setSendForm({ id: c.id, v: { ...sendValues, send_at: e.target.value } })} />
                    </label>
                    <label className="text-sm">
                      {t('adminCampaigns.fTimezone')}
                      <input className={inputCls} dir="ltr" value={sendValues.timezone} onChange={(e) => setSendForm({ id: c.id, v: { ...sendValues, timezone: e.target.value } })} />
                    </label>
                    <label className="flex items-center gap-2 text-sm">
                      <input type="checkbox" checked={sendValues.quiet_hours_enabled} onChange={(e) => setSendForm({ id: c.id, v: { ...sendValues, quiet_hours_enabled: e.target.checked } })} />
                      {t('adminCampaigns.fQuiet')}
                    </label>
                  </div>
                  {confirmSend ? (
                    <div ref={focusOnMount} tabIndex={-1} className="flex flex-wrap items-center gap-2" role="group" aria-label={t('adminCampaigns.confirmSendAsk')}>
                      <span className="text-sm">
                        {recipients[c.id] !== undefined && recipients[c.id] >= MIN_GROUP
                          ? t('adminCampaigns.confirmSendAskN', { n: nf.format(recipients[c.id]) })
                          : t('adminCampaigns.confirmSendAsk')}
                      </span>
                      <button type="button" className={btnCls} disabled={busy} onClick={() => send.mutate({ id: c.id, v: sendValues })}>{t('adminCampaigns.confirmSendYes')}</button>
                      <button type="button" className={btnCls} onClick={() => setConfirmSend(false)}>{t('adminCampaigns.confirmSendNo')}</button>
                    </div>
                  ) : (
                    <button type="button" className={btnCls} disabled={busy} onClick={() => setConfirmSend(true)}>
                      {sendValues.send_at ? t('adminCampaigns.startScheduled') : t('adminCampaigns.startSend')}
                    </button>
                  )}
                  {sendValues.send_at && <p className="text-xs text-muted-foreground">{t('adminCampaigns.scheduleNoCron')}</p>}
                  <p className="text-xs text-muted-foreground">{t('adminCampaigns.outboxNote')}</p>
                </>
              )}
            </div>
          )}

          {c.status === 'scheduled' && !scheduleDue && (
            <div>
              <p className="text-sm">{t('adminCampaigns.scheduledFor', { when: when(c.send_at) })}</p>
              <p className="text-xs text-muted-foreground">{t('adminCampaigns.scheduledNoCron')}</p>
            </div>
          )}
          {c.status === 'paused' && <p className="text-sm" data-testid="paused-note">{t('adminCampaigns.pausedNote')}</p>}
          {(c.status === 'sending' || scheduleDue) && (
            <div>
              <button type="button" className={btnCls} disabled={busy} onClick={() => act.mutate({ id: c.id, verb: 'send-next-batch' })}>{t('adminCampaigns.nextBatch')}</button>
              <p className="text-xs text-muted-foreground mt-1">{t('adminCampaigns.nextBatchNote')}</p>
            </div>
          )}

          {CANCELLABLE.includes(c.status) &&
            (confirmCancel ? (
              <div ref={focusOnMount} tabIndex={-1} className="flex flex-wrap items-center gap-2" role="group" aria-label={t('adminCampaigns.cancelAsk')}>
                <span className="text-sm">{t('adminCampaigns.cancelAsk')}</span>
                <button type="button" className={btnCls} disabled={busy} onClick={() => act.mutate({ id: c.id, verb: 'cancel' })}>{t('adminCampaigns.cancelYes')}</button>
                <button type="button" className={btnCls} onClick={() => setConfirmCancel(false)}>{t('adminCampaigns.cancelNo')}</button>
              </div>
            ) : (
              <button type="button" className={btnCls} disabled={busy} onClick={() => setConfirmCancel(true)}>{t('adminCampaigns.cancel')}</button>
            ))}

          {showReport && (
            <div data-testid="campaign-report">
              <h3 className="font-semibold mb-1">{t('adminCampaigns.reportTitle')}</h3>
              {report.isLoading && <p className="text-sm">{t('adminCampaigns.loading')}</p>}
              {report.isError && <p role="alert" className="text-sm">{t('adminCampaigns.reportError')}</p>}
              {report.data && report.data.total === 0 && <p className="text-sm">{t('adminCampaigns.reportEmpty')}</p>}
              {report.data && report.data.total > 0 && (
                <dl className="grid grid-cols-2 sm:grid-cols-5 gap-2 text-sm">
                  {REPORT_FIELDS.map((f) => (
                    <div key={f}><dt className="text-gray-500">{labels.report[f]}</dt><dd data-testid={`report-${f}`}>{nf.format(report.data[f])}</dd></div>
                  ))}
                </dl>
              )}
            </div>
          )}
        </section>
      )}

      <section aria-labelledby="camp-new-title">
        <h2 id="camp-new-title" className="text-lg font-semibold mb-2">{t('adminCampaigns.newTitle')}</h2>
        <CampaignForm ctx={ctx} key={`new-${newCount}`} initial={initialValues()} submitLabel={t('adminCampaigns.create')} onSubmit={(v) => create.mutate(v)} />
      </section>
    </div>,
  );
}
