import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import client from '@/api/client';
import { Bdi } from '@/components/ui/Bdi';
import { fmtDate } from '@/lib/formatAdmin';
import { TabState, useCohortData, useLocalized } from './AdminCohortShared';

// WG-7: the write actions of the cohort admin page. Each one calls an endpoint that exists in
// backend/api/programs/urls.py. Server errors are shown as the server words them (detail, detail_ar).

/** The server's own error text when it sends one, else the plain error line. Never logs the request. */
function useErrorText() {
  const { t } = useTranslation();
  const { pick } = useLocalized();
  return (err: unknown): string => {
    const d = (err as { response?: { data?: { code?: string; detail?: string; detail_ar?: string } } } | null)?.response?.data;
    // The server puts a bare field name (for example "key") in detail for invalid_field: show a plain line instead.
    if (d?.code === 'invalid_field') return t('b3.invalidField');
    if (d?.code === 'already_pinned') return t('b3.version.alreadyPinned');
    const text = pick(d?.detail, d?.detail_ar);
    return text && !/^[a-z_]+$/.test(text) ? text : t('b3.actionError');
  };
}

function Alert({ text }: { text: string | null }) {
  return text ? <p role="alert" className="text-red-700">{text}</p> : null;
}

const PRESS = 'px-2 py-1 border rounded text-xs me-1';



interface AttRow { user: number; email: string; status: string | null; method: string | null }

/** Attendance of one session: GET the roll, POST one mark. Endpoint: sessions/<id>/attendance/. */
export function AttendancePanel({ cohortId, sessionId }: { cohortId: number; sessionId: number }) {
  const { t } = useTranslation();
  const errText = useErrorText();
  const qc = useQueryClient();
  const path = `sessions/${sessionId}/attendance`;
  const q = useCohortData<{ count: number; present: number; results: AttRow[] }>(cohortId, path);
  const mark = useMutation({
    mutationFn: async (v: { user: number; status: string }) =>
      (await client.post(`/programs/admin/cohorts/${cohortId}/${path}/`, v)).data,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['admin-cohort', cohortId, path] }),
  });
  const rows = q.data?.results ?? [];
  // Static t() calls so the admin i18n gate can see the keys.
  const marks = [
    ['present', t('b3.tracking.present')],
    ['absent', t('b3.tracking.absent')],
    ['excused', t('b3.tracking.excused')],
  ] as const;
  return (
    <section aria-label={t('b3.attendance.title')} className="mt-4 space-y-2">
      <h2 className="font-semibold">{t('b3.attendance.title')}</h2>
      <TabState query={q} empty={rows.length === 0}>
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b">
              <th scope="col" className="text-start py-2 pe-3">{t('b3.roster.email')}</th>
              <th scope="col" className="text-start py-2 pe-3">{t('b3.roster.status')}</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.user} className="border-b">
                <td className="py-2 pe-3"><Bdi dir="ltr">{r.email}</Bdi></td>
                <td className="py-2 pe-3">
                  {marks.map(([s, label]) => (
                    <button
                      key={s}
                      type="button"
                      className={PRESS}
                      aria-pressed={r.status === s}
                      aria-label={t('b3.rowAction', { action: label, who: r.email })}
                      disabled={mark.isPending}
                      onClick={() => mark.mutate({ user: r.user, status: s })}
                    >
                      {label}
                    </button>
                  ))}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </TabState>
      <Alert text={mark.isError ? errText(mark.error) : null} />
    </section>
  );
}

interface Risk { id: number; email: string; reason_en: string; reason_ar: string; status: string; created_at: string }

/** Open at-risk tasks: GET at-risk-tasks/, PATCH at-risk-tasks/<id>/ {status}. The server decides who may see it. */
export function AtRiskPanel({ cohortId }: { cohortId: number }) {
  const { t } = useTranslation();
  const { lang, pick } = useLocalized();
  const errText = useErrorText();
  const qc = useQueryClient();
  const q = useCohortData<{ count: number; results: Risk[] }>(cohortId, 'at-risk-tasks');
  const close = useMutation({
    mutationFn: async (v: { id: number; status: 'done' | 'dismissed' }) =>
      (await client.patch(`/programs/admin/cohorts/${cohortId}/at-risk-tasks/${v.id}/`, { status: v.status })).data,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['admin-cohort', cohortId, 'at-risk-tasks'] }),
  });
  const rows = q.data?.results ?? [];
  const dismiss = (id: number) => {
    if (window.confirm(t('b3.atRisk.confirmDismiss'))) close.mutate({ id, status: 'dismissed' });
  };
  return (
    <section aria-label={t('b3.tracking.atRisk')}>
      <h2 className="font-semibold mb-2">{t('b3.tracking.atRisk')}</h2>
      <TabState query={q} empty={rows.length === 0}>
        <ul className="space-y-2">
          {rows.map((r) => (
            <li key={r.id} className="flex flex-wrap items-center gap-2">
              <Bdi dir="ltr">{r.email}</Bdi>
              <span>{pick(r.reason_en, r.reason_ar)}</span>
              <Bdi>{fmtDate(r.created_at, lang)}</Bdi>
              <button type="button" className={PRESS} aria-label={t('b3.rowAction', { action: t('b3.atRisk.done'), who: r.email })} disabled={close.isPending} onClick={() => close.mutate({ id: r.id, status: 'done' })}>
                {t('b3.atRisk.done')}
              </button>
              <button type="button" className={PRESS} aria-label={t('b3.rowAction', { action: t('b3.atRisk.dismiss'), who: r.email })} disabled={close.isPending} onClick={() => dismiss(r.id)}>
                {t('b3.atRisk.dismiss')}
              </button>
            </li>
          ))}
        </ul>
      </TabState>
      <Alert text={close.isError ? errText(close.error) : null} />
    </section>
  );
}

interface Automation { key: string; enabled: boolean; send_mode: string; effective_mode: string }

/** Turn one automation on or off: PATCH automations/ {key, enabled}. The server returns the new list. */
export function AutomationSwitch({ cohortId, row }: { cohortId: number; row: Automation }) {
  const { t } = useTranslation();
  const errText = useErrorText();
  const qc = useQueryClient();
  const flip = useMutation({
    mutationFn: async () =>
      (await client.patch<{ results: Automation[] }>(`/programs/admin/cohorts/${cohortId}/automations/`, { key: row.key, enabled: !row.enabled })).data,
    onSuccess: (data) => qc.setQueryData(['admin-cohort', cohortId, 'automations'], data),
  });
  return (
    <>
      <button type="button" className={PRESS} aria-pressed={row.enabled} disabled={flip.isPending} onClick={() => flip.mutate()}>
        {row.enabled ? t('b3.automations.turnOff') : t('b3.automations.turnOn')}
      </button>
      <Alert text={flip.isError ? errText(flip.error) : null} />
    </>
  );
}

interface Version { id: number; number: number; status: string; changelog_en: string; changelog_ar: string; published_at: string | null }

/** Program versions: GET programs/<id>/versions/, POST cohorts/<id>/version/ {version_id}. Flag off gives 404. */
export function VersionPanel({ cohortId, programId }: { cohortId: number; programId: number }) {
  const { t } = useTranslation();
  const { lang, pick } = useLocalized();
  const errText = useErrorText();
  // null: nothing to say. 'offered': waits for a second super admin. 'pinned': the cohort took it at once.
  const [done, setDone] = useState<'offered' | 'pinned' | null>(null);
  const q = useQuery({
    queryKey: ['admin-cohort-versions', programId],
    queryFn: async () => (await client.get<{ results: Version[] }>(`/programs/admin/programs/${programId}/versions/`)).data,
    enabled: Number.isInteger(programId) && programId > 0,
    retry: false,
  });
  const offer = useMutation({
    mutationFn: async (versionId: number) =>
      (await client.post(`/programs/admin/cohorts/${cohortId}/version/`, { version_id: versionId })).data,
    onSuccess: (data: { result?: string } | undefined) => setDone(data?.result === 'pinned' ? 'pinned' : data?.result === 'offered' ? 'offered' : null),
  });
  const rows = q.data?.results ?? [];
  const send = (v: Version) => {
    setDone(null);
    if (window.confirm(t('b3.version.confirmOffer', { number: v.number }))) offer.mutate(v.id);
  };
  return (
    <section aria-label={t('b3.version.title')} className="space-y-2">
      <h2 className="font-semibold">{t('b3.version.title')}</h2>
      <TabState query={q} empty={rows.length === 0}>
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b">
              <th scope="col" className="text-start py-2 pe-3">{t('b3.version.number')}</th>
              <th scope="col" className="text-start py-2 pe-3">{t('b3.roster.status')}</th>
              <th scope="col" className="text-start py-2 pe-3">{t('b3.version.changelog')}</th>
              <th scope="col" className="text-start py-2 pe-3">{t('b3.version.published')}</th>
              <th scope="col" className="py-2"><span className="sr-only">{t('b3.version.offer')}</span></th>
            </tr>
          </thead>
          <tbody>
            {rows.map((v) => (
              <tr key={v.id} className="border-b">
                <td className="py-2 pe-3"><Bdi>{`v${v.number}`}</Bdi></td>
                <td className="py-2 pe-3"><Bdi>{v.status}</Bdi></td>
                <td className="py-2 pe-3">{pick(v.changelog_en, v.changelog_ar)}</td>
                <td className="py-2 pe-3">{v.published_at ? <Bdi>{fmtDate(v.published_at, lang)}</Bdi> : '-'}</td>
                <td className="py-2">
                  {v.status === 'published' && (
                    <button type="button" className={PRESS} disabled={offer.isPending} onClick={() => send(v)}>
                      {t('b3.version.offer')}
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </TabState>
      {done === 'offered' && <p role="status">{t('b3.version.offered')}</p>}
      {done === 'pinned' && <p role="status">{t('b3.version.pinned')}</p>}
      <Alert text={offer.isError ? errText(offer.error) : null} />
    </section>
  );
}
