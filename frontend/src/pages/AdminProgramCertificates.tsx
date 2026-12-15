import { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { pageDir } from '@/lib/pageDir';
import client from '@/api/client';
import StaffStepUp from '@/components/admin/StaffStepUp';
import { certErrorText, programCertsApi, type CertReasonLabel, type CertRule } from '@/api/programCerts';

// Certificate approval (RQ-082, P19-A9-T3). Staff only. The server decides everything: it answers 403 to
// non-staff and 404 while PROGRAMS_CERT_RULES_ENABLED is off. Eligibility is read from server state, never
// from this page. Approval needs a recent second-factor check (the step-up prompt below).

interface CohortRow {
  id: number;
  name: string;
  program_title_en: string;
  program_title_ar: string;
}

const httpStatus = (e: unknown) => (e as { response?: { status?: number } } | null)?.response?.status;
const field = 'rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-sm';
const primary = 'px-3 py-1.5 text-sm rounded-md bg-teal-700 text-white hover:bg-teal-800 disabled:opacity-50';
const plain = 'px-3 py-1.5 text-sm rounded-md bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700 disabled:opacity-50';

export default function AdminProgramCertificates() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const qc = useQueryClient();
  const [cohortText, setCohortText] = useState('');
  const [cohort, setCohort] = useState<number | null>(null);
  const [picked, setPicked] = useState<number[]>([]);
  const [confirming, setConfirming] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [draft, setDraft] = useState<Omit<CertRule, 'cohort'> | null>(null);

  const cohorts = useQuery({
    queryKey: ['cert-cohort-list'],
    queryFn: async () => (await client.get<{ results: CohortRow[] }>('/programs/admin/instructor/cohorts/')).data.results,
    retry: false,
  });
  const probe = useQuery({
    queryKey: ['cert-overview'],
    queryFn: async () => (await programCertsApi.overview()).data,
    retry: false,
  });
  const rule = useQuery({
    queryKey: ['cert-rule', cohort],
    queryFn: async () => (await programCertsApi.rule(cohort!)).data.rule,
    enabled: cohort !== null,
    retry: false,
  });
  const preview = useQuery({
    queryKey: ['cert-preview', cohort],
    queryFn: async () => (await programCertsApi.preview(cohort!)).data,
    enabled: cohort !== null && !!rule.data,
    retry: false,
  });

  useEffect(() => {
    const r = rule.data;
    setDraft(
      r
        ? { min_attendance_percent: r.min_attendance_percent, require_assignments: r.require_assignments, require_exam: r.require_exam, require_approval: r.require_approval }
        : { min_attendance_percent: 0, require_assignments: false, require_exam: false, require_approval: true },
    );
  }, [rule.data, cohort]);

  const save = useMutation({
    mutationFn: () => programCertsApi.setRule(cohort!, draft!),
    onSuccess: () => {
      setError('');
      setMessage(t('programCerts.ruleSaved'));
      qc.invalidateQueries({ queryKey: ['cert-rule', cohort] });
      qc.invalidateQueries({ queryKey: ['cert-preview', cohort] });
    },
    onError: (e) => setError(certErrorText(e, isAr, t('programCerts.saveError'))),
  });

  const approve = useMutation({
    mutationFn: () => programCertsApi.approve(cohort!, picked),
    onSuccess: ({ data }) => {
      setError('');
      setConfirming(false);
      setPicked([]);
      setMessage(
        `${t('programCerts.approvedCount', { count: data.issued.length })} ${data.skipped.length ? t('programCerts.skippedCount', { count: data.skipped.length }) : ''}`.trim(),
      );
      qc.invalidateQueries({ queryKey: ['cert-preview', cohort] });
    },
    onError: (e) => {
      setConfirming(false);
      const st = httpStatus(e);
      const detail = (e as { response?: { data?: { detail?: string } } })?.response?.data?.detail ?? '';
      setError(
        st === 403 && /second-factor/i.test(detail)
          ? t('programCerts.stepUpNeeded')
          : certErrorText(e, isAr, t('programCerts.approveError')),
      );
    },
  });

  const label = (l: CertReasonLabel) => l[i18n.language as 'ar' | 'en'] ?? l.en;
  const rows = preview.data?.rows ?? [];
  const eligible = rows.filter((r) => r.eligible);
  // The overview answers 404 while the flag is off and 403 to non-staff; it is the page's on/off probe.
  const flagOff = httpStatus(probe.error) === 404;
  const forbidden = httpStatus(probe.error) === 403;
  const noRule = cohort !== null && !rule.isLoading && !rule.error && !rule.data;

  const toggle = (id: number) => {
    setConfirming(false);
    setPicked((p) => (p.includes(id) ? p.filter((x) => x !== id) : [...p, id]));
  };
  const open = (id: number) => {
    setCohort(id);
    setPicked([]);
    setConfirming(false);
    setMessage('');
    setError('');
  };
  const openTyped = () => {
    const n = Number(cohortText);
    if (Number.isInteger(n) && n > 0) open(n);
  };

  return (
    <div className="container mx-auto px-4 py-8" dir={pageDir(i18n.language)} data-testid="cert-approval">
      <SEO title={t('programCerts.approvalTitle')} description={t('programCerts.approvalTitle')} url="/admin/programs/certificates" />
      <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
        <h1 className="text-2xl font-bold">{t('programCerts.approvalTitle')}</h1>
        <Link to="/admin/programs/certificates/overview" className="text-teal-700 underline">
          {t('programCerts.overviewLink')}
        </Link>
      </div>

      {probe.isLoading ? (
        <p>{t('programCerts.loading')}</p>
      ) : forbidden ? (
        <p>{t('programCerts.staffOnly')}</p>
      ) : flagOff ? (
        <p data-testid="cert-off">{t('programCerts.notOn')}</p>
      ) : (
        <>
          <div className="flex flex-wrap items-end gap-3 mb-6">
            {(cohorts.data ?? []).length > 0 && (
              <div>
                <label htmlFor="cert-cohort-pick" className="block text-sm font-medium mb-1">{t('programCerts.pickCohort')}</label>
                <select id="cert-cohort-pick" className={field} value={cohort ?? ''} onChange={(e) => e.target.value && open(Number(e.target.value))}>
                  <option value="">{t('programCerts.choose')}</option>
                  {(cohorts.data ?? []).map((c) => (
                    <option key={c.id} value={c.id}>
                      {(isAr && c.program_title_ar ? c.program_title_ar : c.program_title_en)} / {c.name}
                    </option>
                  ))}
                </select>
              </div>
            )}
            <div>
              <label htmlFor="cert-cohort-id" className="block text-sm font-medium mb-1">{t('programCerts.cohortNumber')}</label>
              <input id="cert-cohort-id" dir="ltr" inputMode="numeric" className={`${field} w-28`} value={cohortText} onChange={(e) => setCohortText(e.target.value.replace(/\D/g, ''))} />
            </div>
            <button type="button" className={plain} onClick={openTyped} disabled={!cohortText}>{t('programCerts.open')}</button>
          </div>

          {message && <p role="status" className="mb-3 text-sm text-green-700 dark:text-green-300" data-testid="cert-message">{message}</p>}
          {error && <p role="alert" className="mb-3 text-sm text-red-600" data-testid="cert-error">{error}</p>}

          {cohort !== null && (rule.isLoading ? <p>{t('programCerts.loading')}</p> : rule.error ? (
            <p role="alert" className="text-red-600">{certErrorText(rule.error, isAr, t('programCerts.loadError'))}</p>
          ) : draft && (
            <section className="mb-8 rounded-md border border-gray-300 dark:border-gray-600 p-4" aria-labelledby="cert-rule-h">
              <h2 id="cert-rule-h" className="text-lg font-semibold mb-2">{t('programCerts.ruleTitle')}</h2>
              {noRule && <p className="text-sm mb-2" data-testid="cert-no-rule">{t('programCerts.ruleNone')}</p>}
              <div className="flex flex-wrap items-end gap-4">
                <div>
                  <label htmlFor="cert-att" className="block text-sm font-medium mb-1">{t('programCerts.minAttendance')}</label>
                  <input id="cert-att" dir="ltr" inputMode="numeric" className={`${field} w-24`} value={draft.min_attendance_percent}
                    onChange={(e) => setDraft({ ...draft, min_attendance_percent: Math.min(100, Number(e.target.value.replace(/\D/g, '')) || 0) })} />
                </div>
                {([
                  ['require_assignments', t('programCerts.requireAssignments')],
                  ['require_exam', t('programCerts.requireExam')],
                  ['require_approval', t('programCerts.requireApproval')],
                ] as const).map(([k, text]) => (
                  <label key={k} className="flex items-center gap-2 text-sm">
                    <input type="checkbox" checked={draft[k]} onChange={(e) => setDraft({ ...draft, [k]: e.target.checked })} />
                    {text}
                  </label>
                ))}
                <button type="button" className={primary} disabled={save.isPending} onClick={() => save.mutate()}>{t('programCerts.saveRule')}</button>
              </div>
            </section>
          ))}

          {cohort !== null && !!rule.data && (
            <section aria-labelledby="cert-prev-h">
              <h2 id="cert-prev-h" className="text-lg font-semibold mb-2">{t('programCerts.previewTitle')}</h2>
              {preview.isLoading ? <p>{t('programCerts.loading')}</p> : preview.error ? (
                <p role="alert" className="text-red-600">{certErrorText(preview.error, isAr, t('programCerts.loadError'))}</p>
              ) : rows.length === 0 ? (
                <p data-testid="cert-empty">{t('programCerts.noLearners')}</p>
              ) : (
                <>
                  <p className="text-sm mb-2" data-testid="cert-eligible-count">{t('programCerts.eligibleCount', { count: eligible.length })}</p>
                  <table className="w-full text-sm mb-4">
                    <thead>
                      <tr className="border-b">
                        <th className="text-start py-2 w-10">
                          <input
                            type="checkbox"
                            aria-label={t('programCerts.selectAll')}
                            checked={eligible.length > 0 && picked.length === eligible.length}
                            onChange={(e) => { setConfirming(false); setPicked(e.target.checked ? eligible.map((r) => r.user) : []); }}
                          />
                        </th>
                        <th className="text-start py-2">{t('programCerts.learner')}</th>
                        <th className="text-start py-2">{t('programCerts.status')}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {rows.map((r) => (
                        <tr key={r.user} className="border-b align-top" data-testid={`cert-row-${r.user}`}>
                          <td className="py-2">
                            {r.eligible && (
                              <input type="checkbox" aria-label={r.email} checked={picked.includes(r.user)} onChange={() => toggle(r.user)} />
                            )}
                          </td>
                          <td className="py-2" dir="ltr">{r.email}</td>
                          <td className="py-2">
                            {r.eligible ? (
                              <span className="text-green-700 dark:text-green-300">{t('programCerts.ready')}</span>
                            ) : (
                              <div>
                                <span className="font-medium">{t('programCerts.held')}</span>
                                <ul className="list-disc ps-5">
                                  {r.reason_labels.map((l) => <li key={l.code}>{label(l)}</li>)}
                                </ul>
                              </div>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>

                  <StaffStepUp />
                  {confirming ? (
                    <div role="alertdialog" aria-label={t('programCerts.confirmTitle')} className="rounded-md border border-amber-400 p-3 mb-2" data-testid="cert-confirm">
                      <p className="text-sm mb-2">{t('programCerts.confirmBody', { count: picked.length })}</p>
                      <div className="flex gap-2">
                        <button type="button" className={primary} disabled={approve.isPending} onClick={() => approve.mutate()} data-testid="cert-confirm-yes">
                          {t('programCerts.confirmYes')}
                        </button>
                        <button type="button" className={plain} onClick={() => setConfirming(false)}>{t('programCerts.cancel')}</button>
                      </div>
                    </div>
                  ) : (
                    <button type="button" className={primary} disabled={picked.length === 0} onClick={() => setConfirming(true)} data-testid="cert-approve">
                      {t('programCerts.approveButton', { count: picked.length })}
                    </button>
                  )}
                </>
              )}
            </section>
          )}
        </>
      )}
    </div>
  );
}
