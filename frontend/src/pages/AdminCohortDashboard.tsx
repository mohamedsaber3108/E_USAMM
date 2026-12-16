import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import client from '@/api/client';
import { Badge } from '@/components/ui/badge';
import { Bdi } from '@/components/ui/Bdi';
import { fmtNumber } from '@/lib/formatAdmin';

// Cohort dashboard (P19-A6-T4). Staff and the instructors of a cohort. The server decides who may see
// what: a learner gets 403, and everything answers 404 while PROGRAMS_DASHBOARD_ENABLED is off.
// Learners show as ids only. No names and no emails reach this page.

interface CohortRow {
  id: number;
  name: string;
  status: string;
  program: number;
  program_title_en: string;
  program_title_ar: string;
  learners: number;
  at_risk: number;
  open_tasks: number;
}

interface Dash {
  funnel: { key: string; count: number; label_en: string; label_ar: string }[];
  states: { key: string; count: number; label_en: string; label_ar: string }[];
  progress: { from: number; to: number; count: number }[];
  attendance: {
    session: number; title_en: string; title_ar: string;
    present: number; absent: number; excused: number; unmarked: number; rate: number;
  }[];
  at_risk: {
    open: number;
    results: { task: number; user: number; reason_en: string; reason_ar: string }[];
  };
  materials: Record<string, number>;
}

export default function AdminCohortDashboard() {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const isAr = lang.startsWith('ar');
  const n = (v: number) => fmtNumber(v, lang);
  // Static label map: literal keys only, an unknown server value shows as it is.
  const materialLabel = (k: string) => {
    if (k === 'published') return t('adminCohortDashboard.matPublished');
    if (k === 'scheduled') return t('adminCohortDashboard.matScheduled');
    if (k === 'instructor_only') return t('adminCohortDashboard.matInstructorOnly');
    if (k === 'internal') return t('adminCohortDashboard.matInternal');
    return k;
  };
  const [picked, setPicked] = useState<number | null>(null);

  const list = useQuery({
    queryKey: ['instructor-cohorts'],
    queryFn: async () => (await client.get<{ count: number; results: CohortRow[] }>('/programs/admin/instructor/cohorts/')).data,
    retry: false,
  });
  const dash = useQuery({
    queryKey: ['cohort-dashboard', picked],
    queryFn: async () => (await client.get<Dash>(`/programs/admin/cohorts/${picked}/dashboard/`)).data,
    enabled: picked !== null,
    retry: false,
  });

  const status = (list.error as { response?: { status?: number } } | null)?.response?.status;
  const rows = list.data?.results ?? [];
  const d = dash.data;

  const exportCsv = async () => {
    const r = await client.get(`/programs/admin/cohorts/${picked}/dashboard/export/`, { responseType: 'blob' });
    const url = URL.createObjectURL(r.data as Blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `cohort-${picked}-dashboard.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="container mx-auto px-4 py-8" dir={isAr ? 'rtl' : 'ltr'}>
      <SEO title={t('adminCohortDashboard.title')} description={t('adminCohortDashboard.seoDescription')} url="/admin/programs/cohorts" />
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-bold">{t('adminCohortDashboard.title')}</h1>
        <Link to="/admin/programs" className="text-teal-700 underline">
          {t('adminCohortDashboard.back')}
        </Link>
      </div>

      {list.isLoading ? (
        <p>{t('adminCohortDashboard.loading')}</p>
      ) : status === 404 ? (
        <p>{t('adminCohortDashboard.notEnabled')}</p>
      ) : status === 403 ? (
        <p>{t('adminCohortDashboard.staffOnly')}</p>
      ) : rows.length === 0 ? (
        <p>{t('adminCohortDashboard.empty')}</p>
      ) : (
        <table className="w-full text-sm mb-8">
          <thead>
            <tr className="border-b">
              <th className="text-start py-2">{t('adminCohortDashboard.colProgram')}</th>
              <th className="text-start py-2">{t('adminCohortDashboard.colLearners')}</th>
              <th className="text-start py-2">{t('adminCohortDashboard.colAtRisk')}</th>
              <th className="text-start py-2">{t('adminCohortDashboard.colOpenTasks')}</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id} className="border-b">
                <td className="py-2">
                  <button type="button" className="text-teal-700 underline" onClick={() => setPicked(r.id)}>
                    <Bdi>{isAr && r.program_title_ar ? r.program_title_ar : r.program_title_en}</Bdi> / <Bdi>{r.name}</Bdi>
                  </button>{' '}
                  <Badge variant="outline"><Bdi>{r.status}</Bdi></Badge>{' '}
                  <Link to={`/admin/programs/${r.program}/cohorts/${r.id}`} className="text-teal-700 underline">
                    {t('b3.openCohort')}
                  </Link>
                </td>
                <td className="py-2">{n(r.learners)}</td>
                <td className="py-2">{n(r.at_risk)}</td>
                <td className="py-2">{n(r.open_tasks)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {picked !== null && dash.isLoading && <p>{t('adminCohortDashboard.loading')}</p>}
      {d && (
        <div className="space-y-8">
          <div className="flex justify-end">
            <button type="button" className="rounded border px-3 py-2" onClick={exportCsv}>
              {t('adminCohortDashboard.exportCsv')}
            </button>
          </div>

          <section aria-label={t('adminCohortDashboard.funnel')}>
            <h2 className="font-semibold mb-2">{t('adminCohortDashboard.funnel')}</h2>
            <ul className="space-y-1">
              {d.funnel.map((f) => (
                <li key={f.key} className="flex gap-3">
                  <span className="w-48">{isAr ? f.label_ar : f.label_en}</span>
                  <span className="font-medium">{n(f.count)}</span>
                </li>
              ))}
            </ul>
          </section>

          <section aria-label={t('adminCohortDashboard.states')}>
            <h2 className="font-semibold mb-2">{t('adminCohortDashboard.states')}</h2>
            <ul className="flex flex-wrap gap-2">
              {d.states.map((s) => (
                <li key={s.key}>
                  <Badge variant="outline">{(isAr ? s.label_ar : s.label_en) + ': '}<Bdi>{n(s.count)}</Bdi></Badge>
                </li>
              ))}
            </ul>
          </section>

          <section aria-label={t('adminCohortDashboard.progress')}>
            <h2 className="font-semibold mb-2">{t('adminCohortDashboard.progress')}</h2>
            <ul className="space-y-1">
              {d.progress.map((b) => (
                <li key={b.from} className="flex gap-3">
                  <Bdi className="w-48" dir="ltr">{b.from === b.to ? `${n(b.from)}%` : `${n(b.from)}–${n(b.to)}%`}</Bdi>
                  <span className="font-medium">{n(b.count)}</span>
                </li>
              ))}
            </ul>
          </section>

          <section aria-label={t('adminCohortDashboard.attendance')}>
            <h2 className="font-semibold mb-2">{t('adminCohortDashboard.attendance')}</h2>
            {d.attendance.length === 0 ? (
              <p>{t('adminCohortDashboard.noSessions')}</p>
            ) : (
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b">
                    <th className="text-start py-2">{t('adminCohortDashboard.colSession')}</th>
                    <th className="text-start py-2">{t('adminCohortDashboard.colPresent')}</th>
                    <th className="text-start py-2">{t('adminCohortDashboard.colAbsent')}</th>
                    <th className="text-start py-2">{t('adminCohortDashboard.colExcused')}</th>
                    <th className="text-start py-2">{t('adminCohortDashboard.colUnmarked')}</th>
                    <th className="text-start py-2">{t('adminCohortDashboard.colRate')}</th>
                  </tr>
                </thead>
                <tbody>
                  {d.attendance.map((a) => (
                    <tr key={a.session} className="border-b">
                      <td className="py-2"><Bdi>{isAr && a.title_ar ? a.title_ar : a.title_en}</Bdi></td>
                      <td className="py-2">{n(a.present)}</td>
                      <td className="py-2">{n(a.absent)}</td>
                      <td className="py-2">{n(a.excused)}</td>
                      <td className="py-2">{n(a.unmarked)}</td>
                      <td className="py-2"><Bdi dir="ltr">{n(a.rate)}%</Bdi></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>

          <section aria-label={t('adminCohortDashboard.atRisk')}>
            <h2 className="font-semibold mb-2">
              {t('adminCohortDashboard.atRisk')} ({n(d.at_risk.open)})
            </h2>
            <ul className="space-y-1">
              {d.at_risk.results.map((r) => (
                <li key={r.task}>
                  {t('adminCohortDashboard.learnerNo', { id: r.user })}: {isAr ? r.reason_ar : r.reason_en}
                </li>
              ))}
            </ul>
          </section>

          <section aria-label={t('adminCohortDashboard.materials')}>
            <h2 className="font-semibold mb-2">{t('adminCohortDashboard.materials')}</h2>
            <ul className="flex flex-wrap gap-2">
              {Object.entries(d.materials).map(([k, v]) => (
                <li key={k}>
                  <Badge variant="outline">{materialLabel(k) + ': '}<Bdi>{n(v)}</Bdi></Badge>
                </li>
              ))}
            </ul>
          </section>
        </div>
      )}
    </div>
  );
}
