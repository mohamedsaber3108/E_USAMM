import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { pageDir } from '@/lib/pageDir';
import { fmtDate } from '@/lib/formatAdmin';
import client from '@/api/client';
import { useAuth } from '@/contexts/AuthContext';
import {
  gradingErrorText,
  programGradingApi,
  type GradeBody,
  type GradingAssignment,
  type QueueItem,
} from '@/api/programGrading';

// Grader queue (WG-1, P19-A7). The server decides everything: 403 when the user has no grading role on
// the cohort, 404 while PROGRAMS_ASSIGNMENTS_ENABLED is off. Opening an item claims it; only the
// claim holder can save a grade. Nothing here widens access.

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

function GradeForm({
  cohort, item, assignment, isAr, onDone, onBack,
}: {
  cohort: number;
  item: QueueItem;
  assignment: GradingAssignment | undefined;
  isAr: boolean;
  onDone: (released: boolean) => void;
  onBack: () => void;
}) {
  const { t } = useTranslation();
  const rubric = assignment?.rubric ?? null;
  const [points, setPoints] = useState(item.grade?.points != null ? String(item.grade.points) : '');
  const [scores, setScores] = useState<Record<string, string>>(
    Object.fromEntries(Object.entries(item.grade?.rubric_scores ?? {}).map(([k, v]) => [k, String(v)])),
  );
  const [feedback, setFeedback] = useState(item.grade?.feedback ?? '');
  const [error, setError] = useState('');

  const save = useMutation({
    mutationFn: (release: boolean) => {
      const body: GradeBody = { feedback, release };
      if (rubric) body.rubric_scores = Object.fromEntries(rubric.map((c) => [c.key, Number(scores[c.key] ?? '')]));
      else body.points = Number(points);
      return programGradingApi.grade(cohort, item.id, body);
    },
    onSuccess: (_d, release) => onDone(release),
    onError: (e) => setError(gradingErrorText(e, isAr, t('wg1.saveError'))),
  });

  const number = (v: string) => v.replace(/[^\d.]/g, '');
  const title = (c: { title_en: string; title_ar?: string }) => (isAr && c.title_ar ? c.title_ar : c.title_en);
  const link = /^https?:\/\//i.test(item.link_url) ? item.link_url : '';

  return (
    <section aria-label={item.user_email} data-testid="wg1-detail">
      <button type="button" className={`${plain} mb-4`} onClick={onBack}>{t('wg1.back')}</button>
      <p className="font-medium mb-1" dir="ltr">{item.user_email}</p>
      <h2 className="text-lg font-semibold mb-2">{assignment ? title(assignment) : `#${item.assignment}`}</h2>
      <h3 className="text-sm font-medium mt-3 mb-1">{t('wg1.answer')}</h3>
      <p className="whitespace-pre-wrap text-sm mb-2" data-testid="wg1-answer">{item.text || t('wg1.noText')}</p>
      {link && (
        <p className="text-sm mb-1">
          {t('wg1.link')}: <a href={link} target="_blank" rel="noopener noreferrer nofollow" className="text-teal-700 underline" dir="ltr">{link}</a>
        </p>
      )}
      {item.has_file && <p className="text-sm mb-1" dir="auto">{t('wg1.file', { name: item.original_name })}</p>}
      {item.ai_use_declaration && (
        <p className="text-sm mb-1"><span className="font-medium">{t('wg1.aiDeclaration')}:</span> {item.ai_use_declaration}</p>
      )}

      <form
        className="mt-4 space-y-3"
        onSubmit={(e) => { e.preventDefault(); setError(''); save.mutate(false); }}
      >
        {rubric ? (
          <fieldset className="space-y-2">
            <legend className="text-sm font-medium">{t('wg1.rubric')}</legend>
            {rubric.map((c) => (
              <div key={c.key}>
                <label htmlFor={`wg1-c-${c.key}`} className="block text-sm mb-1">{t('wg1.criterionPoints', { title: title(c), max: c.max_points })}</label>
                <input id={`wg1-c-${c.key}`} dir="ltr" inputMode="decimal" className={`${field} w-28`} value={scores[c.key] ?? ''}
                  onChange={(e) => setScores({ ...scores, [c.key]: number(e.target.value) })} />
              </div>
            ))}
          </fieldset>
        ) : (
          <div>
            <label htmlFor="wg1-points" className="block text-sm mb-1">{t('wg1.points', { max: assignment?.max_points ?? '' })}</label>
            <input id="wg1-points" dir="ltr" inputMode="decimal" className={`${field} w-28`} value={points} onChange={(e) => setPoints(number(e.target.value))} />
          </div>
        )}
        <div>
          <label htmlFor="wg1-feedback" className="block text-sm mb-1">{t('wg1.feedback')}</label>
          <textarea id="wg1-feedback" rows={4} maxLength={5000} className={`${field} w-full`} value={feedback} onChange={(e) => setFeedback(e.target.value)} />
        </div>
        {error && <p role="alert" className="text-sm text-red-600" data-testid="wg1-error">{error}</p>}
        <div className="flex flex-wrap gap-2">
          <button type="submit" className={plain} disabled={save.isPending} data-testid="wg1-save">{t('wg1.saveDraft')}</button>
          <button type="button" className={primary} disabled={save.isPending} onClick={() => { setError(''); save.mutate(true); }} data-testid="wg1-release">
            {t('wg1.saveRelease')}
          </button>
        </div>
      </form>
    </section>
  );
}

export default function AdminGradingQueue() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const { user } = useAuth();
  const qc = useQueryClient();
  const [cohortText, setCohortText] = useState('');
  const [cohort, setCohort] = useState<number | null>(null);
  const [openId, setOpenId] = useState<number | null>(null);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  const cohorts = useQuery({
    queryKey: ['wg1-cohorts'],
    queryFn: async () => (await client.get<{ results: CohortRow[] }>('/programs/admin/instructor/cohorts/')).data.results,
    retry: false,
  });
  const queue = useQuery({
    queryKey: ['wg1-queue', cohort],
    queryFn: async () => (await programGradingApi.queue(cohort!)).data.results,
    enabled: cohort !== null,
    retry: false,
  });
  const assignments = useQuery({
    queryKey: ['wg1-assignments', cohort],
    queryFn: async () => (await programGradingApi.assignments(cohort!)).data.results,
    enabled: cohort !== null,
    retry: false,
  });

  const claim = useMutation({
    mutationFn: (id: number) => programGradingApi.claim(cohort!, id),
    onSuccess: (_d, id) => { setError(''); setOpenId(id); qc.invalidateQueries({ queryKey: ['wg1-queue', cohort] }); },
    onError: (e) => setError(gradingErrorText(e, isAr, t('wg1.claimError'))),
  });

  const status = httpStatus(queue.error);
  const flagOff = status === 404;
  const forbidden = status === 403;
  const rows = queue.data ?? [];
  const byId = new Map((assignments.data ?? []).map((a) => [a.id, a]));
  const opened = rows.find((r) => r.id === openId) ?? null;
  const assignmentTitle = (id: number) => {
    const a = byId.get(id);
    return a ? (isAr && a.title_ar ? a.title_ar : a.title_en) : `#${id}`;
  };

  const open = (id: number) => {
    setCohort(id);
    setOpenId(null);
    setMessage('');
    setError('');
  };
  const openTyped = () => {
    const n = Number(cohortText);
    if (Number.isInteger(n) && n > 0) open(n);
  };
  const stateOf = (r: QueueItem) =>
    r.claimed_by !== null && r.claimed_by === user?.id ? t('wg1.claimedByYou')
      : r.claimed_by !== null && r.claimed_at && Date.now() - Date.parse(r.claimed_at) < 30 * 60 * 1000 ? t('wg1.claimedOther')
        : r.grade ? t('wg1.stateDraft') : t('wg1.stateNew');
  const fmt = (iso: string) => fmtDate(iso, i18n.language, { withTime: true });

  return (
    <div className="container mx-auto px-4 py-8" dir={pageDir(i18n.language)} data-testid="wg1-page">
      <SEO title={t('wg1.title')} description={t('wg1.title')} url="/admin/programs/grading" />
      <h1 className="text-2xl font-bold mb-4">{t('wg1.title')}</h1>

      <div className="flex flex-wrap items-end gap-3 mb-6">
        {(cohorts.data ?? []).length > 0 && (
          <div>
            <label htmlFor="wg1-cohort-pick" className="block text-sm font-medium mb-1">{t('wg1.pickCohort')}</label>
            <select id="wg1-cohort-pick" className={field} value={cohort ?? ''} onChange={(e) => e.target.value && open(Number(e.target.value))}>
              <option value="">{t('wg1.choose')}</option>
              {(cohorts.data ?? []).map((c) => (
                <option key={c.id} value={c.id}>{(isAr && c.program_title_ar ? c.program_title_ar : c.program_title_en)} / {c.name}</option>
              ))}
            </select>
          </div>
        )}
        <div>
          <label htmlFor="wg1-cohort-id" className="block text-sm font-medium mb-1">{t('wg1.cohortNumber')}</label>
          <input id="wg1-cohort-id" dir="ltr" inputMode="numeric" className={`${field} w-28`} value={cohortText} onChange={(e) => setCohortText(e.target.value.replace(/\D/g, ''))} />
        </div>
        <button type="button" className={plain} onClick={openTyped} disabled={!cohortText}>{t('wg1.open')}</button>
      </div>

      {message && <p role="status" className="mb-3 text-sm text-green-700 dark:text-green-300" data-testid="wg1-message">{message}</p>}
      {error && <p role="alert" className="mb-3 text-sm text-red-600" data-testid="wg1-claim-error">{error}</p>}

      {cohort !== null && (
        queue.isLoading ? <p>{t('wg1.loading')}</p>
          : forbidden ? <p data-testid="wg1-forbidden">{t('wg1.forbidden')}</p>
            : flagOff ? <p data-testid="wg1-off">{t('wg1.off')}</p>
              : queue.error ? <p role="alert" className="text-red-600" data-testid="wg1-load-error">{t('wg1.loadError')}</p>
                : opened ? (
                  <GradeForm
                    key={opened.id}
                    cohort={cohort}
                    item={opened}
                    assignment={byId.get(opened.assignment)}
                    isAr={isAr}
                    onBack={() => setOpenId(null)}
                    onDone={(released) => {
                      setOpenId(null);
                      setMessage(released ? t('wg1.released') : t('wg1.saved'));
                      qc.invalidateQueries({ queryKey: ['wg1-queue', cohort] });
                    }}
                  />
                ) : rows.length === 0 ? <p data-testid="wg1-empty">{t('wg1.empty')}</p>
                  : (
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b">
                          <th scope="col" className="text-start py-2">{t('wg1.learner')}</th>
                          <th scope="col" className="text-start py-2">{t('wg1.assignment')}</th>
                          <th scope="col" className="text-start py-2">{t('wg1.attempt')}</th>
                          <th scope="col" className="text-start py-2">{t('wg1.submitted')}</th>
                          <th scope="col" className="text-start py-2">{t('wg1.state')}</th>
                          <th scope="col" className="py-2"><span className="sr-only">{t('wg1.review')}</span></th>
                        </tr>
                      </thead>
                      <tbody>
                        {rows.map((r) => (
                          <tr key={r.id} className="border-b" data-testid={`wg1-row-${r.id}`}>
                            <td className="py-2" dir="ltr">{r.user_email}</td>
                            <td className="py-2">{assignmentTitle(r.assignment)}</td>
                            <td className="py-2">{r.attempt}</td>
                            <td className="py-2">{fmt(r.submitted_at)}{r.is_late && <span className="ms-2 text-amber-700">{t('wg1.late')}</span>}</td>
                            <td className="py-2">{stateOf(r)}</td>
                            <td className="py-2">
                              <button type="button" className={primary} disabled={claim.isPending} onClick={() => claim.mutate(r.id)} data-testid={`wg1-open-${r.id}`}>
                                {t('wg1.review')}
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  )
      )}
    </div>
  );
}
