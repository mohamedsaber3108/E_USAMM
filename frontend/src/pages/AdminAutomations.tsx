import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import SEO from '@/components/SEO';
import client from '@/api/client';

// Mail automations (P20-A3/A5, WG-3). Staff only; the API answers 404 while the module flag
// ops_automations_enabled is off. This page only switches an automation on or off and picks its
// send mode. It never sends: the engine stores mail in the outbox, and the outbox approval path
// (the Approvals page) decides what leaves. Mode "auto" is not offered here.

interface AutomationRow {
  key: string;
  name: string;
  trigger: string;
  category: string;
  enabled: boolean;
  send_mode: string;
  effective_mode: string;
  frequency_cap_days: number;
  trigger_known: boolean;
  outbox: Record<string, number>;
}
interface AutomationsData {
  platform_switch_on: boolean;
  modes: string[];
  results: AutomationRow[];
}

const KEY = ['admin-automations'];
const PATH = '/notifications/admin/automations/';
const statusOf = (e: unknown) => (e as { response?: { status?: number } } | null)?.response?.status;

export default function AdminAutomations() {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const list = useQuery({ queryKey: KEY, queryFn: async () => (await client.get<AutomationsData>(PATH)).data, retry: false });
  const save = useMutation({
    mutationFn: async (body: { key: string; enabled?: boolean; send_mode?: string }) => (await client.patch<AutomationsData>(PATH, body)).data,
    onSuccess: (data) => qc.setQueryData(KEY, data),
  });
  const nf = new Intl.NumberFormat(i18n.language);
  const modeNames: Record<string, string> = {
    off: t('adminAutomations.mode_off'),
    draft: t('adminAutomations.mode_draft'),
    approve_each: t('adminAutomations.mode_approve_each'),
    approve_batch: t('adminAutomations.mode_approve_batch'),
    auto: t('adminAutomations.mode_auto'),
  };
  const statusNames: Record<string, string> = {
    draft: t('adminAutomations.status_draft'),
    pending_approval: t('adminAutomations.status_pending_approval'),
    queued: t('adminAutomations.status_queued'),
    sending: t('adminAutomations.status_sending'),
    sent: t('adminAutomations.status_sent'),
    failed: t('adminAutomations.status_failed'),
    blocked: t('adminAutomations.status_blocked'),
    suppressed: t('adminAutomations.status_suppressed'),
    cancelled: t('adminAutomations.status_cancelled'),
  };
  const modeName = (m: string) => modeNames[m] ?? m;

  const status = statusOf(list.error);
  let body;
  if (list.isLoading) body = <p>{t('adminAutomations.loading')}</p>;
  else if (status === 404) body = <p>{t('adminAutomations.off')}</p>;
  else if (status === 403 || status === 401) body = <p>{t('adminAutomations.forbidden')}</p>;
  else if (list.isError || !list.data) body = <p role="alert">{t('adminAutomations.error')}</p>;
  else {
    const rows = list.data.results;
    body = (
      <>
        <p className="text-sm mb-4">{list.data.platform_switch_on ? t('adminAutomations.platformOn') : t('adminAutomations.platformOff')}</p>
        {save.isError && <p role="alert" className="mb-4">{t('adminAutomations.saveError')}</p>}
        {rows.length === 0 ? (
          <p>{t('adminAutomations.empty')}</p>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b">
                <th className="text-start py-2">{t('adminAutomations.colName')}</th>
                <th className="text-start py-2">{t('adminAutomations.colOn')}</th>
                <th className="text-start py-2">{t('adminAutomations.colMode')}</th>
                <th className="text-start py-2">{t('adminAutomations.colMail')}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => {
                const options = list.data!.modes.includes(r.send_mode) ? list.data!.modes : [r.send_mode, ...list.data!.modes];
                return (
                  <tr key={r.key} className="border-b align-top">
                    <td className="py-2">
                      <div className="font-medium">{r.name}</div>
                      <div className="text-xs text-muted-foreground">
                        {r.trigger} · {t('adminAutomations.capDays', { count: r.frequency_cap_days })}
                      </div>
                      {!r.trigger_known && <div className="text-xs" role="note">{t('adminAutomations.triggerMissing')}</div>}
                    </td>
                    <td className="py-2">
                      <input
                        type="checkbox"
                        checked={r.enabled}
                        disabled={save.isPending}
                        aria-label={t('adminAutomations.enabledLabel', { name: r.name })}
                        onChange={(e) => save.mutate({ key: r.key, enabled: e.target.checked })}
                      />
                    </td>
                    <td className="py-2">
                      <select
                        value={r.send_mode}
                        disabled={save.isPending}
                        aria-label={t('adminAutomations.modeLabel', { name: r.name })}
                        onChange={(e) => save.mutate({ key: r.key, send_mode: e.target.value })}
                        className="border rounded px-2 py-1 bg-background"
                      >
                        {options.map((m) => (
                          <option key={m} value={m}>{modeName(m)}</option>
                        ))}
                      </select>
                      {r.effective_mode !== r.send_mode && (
                        <div className="text-xs text-muted-foreground">{t('adminAutomations.effectiveNote', { mode: modeName(r.effective_mode) })}</div>
                      )}
                    </td>
                    <td className="py-2">
                      {Object.keys(r.outbox).length === 0 ? (
                        t('adminAutomations.noMail')
                      ) : (
                        <ul>
                          {Object.entries(r.outbox).map(([s, n]) => (
                            <li key={s}>{statusNames[s] ?? s}: {nf.format(n)}</li>
                          ))}
                        </ul>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
        <p className="mt-4">
          <Link to="/admin/approvals" className="underline">{t('adminAutomations.approvalsLink')}</Link>
        </p>
      </>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8" dir={i18n.dir()}>
      <SEO title={t('adminAutomations.title')} description={t('adminAutomations.title')} url="/admin/ops/automations" />
      <h1 className="text-2xl font-bold">{t('adminAutomations.title')}</h1>
      <p className="text-sm text-muted-foreground mb-4">{t('adminAutomations.subtitle')}</p>
      {body}
    </div>
  );
}
