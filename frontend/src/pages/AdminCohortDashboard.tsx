import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import client from '@/api/client';
import { Badge } from '@/components/ui/badge';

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

const MATERIAL_LABELS: Record<string, [string, string]> = {
  published: ['Published', 'منشور'],
  scheduled: ['Scheduled', 'مجدول'],
  instructor_only: ['Instructor only', 'للمدرّس فقط'],
  internal: ['Internal', 'داخلي'],
};

export default function AdminCohortDashboard() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const tx = (en: string, ar: string) => (isAr ? ar : en);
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
      <SEO title={tx('Cohort dashboard', 'لوحة الدفعة')} description="Cohort dashboard" url="/admin/programs/cohorts" />
      <div className="flex items-center justify-between mb-4">
        <h1 className="text-2xl font-bold">{tx('Cohort dashboard', 'لوحة الدفعة')}</h1>
        <Link to="/admin/programs" className="text-teal-700 underline">
          {tx('Back to programs', 'العودة إلى البرامج')}
        </Link>
      </div>

      {list.isLoading ? (
        <p>{tx('Loading...', 'جاري التحميل...')}</p>
      ) : status === 404 ? (
        <p>{tx('The cohort dashboard is not turned on yet.', 'لوحة الدفعة غير مفعّلة بعد.')}</p>
      ) : status === 403 ? (
        <p>{tx('This page is for staff and instructors.', 'هذه الصفحة للطاقم والمدرّسين.')}</p>
      ) : rows.length === 0 ? (
        <p>{tx('No cohorts yet', 'لا توجد دفعات بعد')}</p>
      ) : (
        <table className="w-full text-sm mb-8">
          <thead>
            <tr className="border-b">
              <th className="text-start py-2">{tx('Program / cohort', 'البرنامج / الدفعة')}</th>
              <th className="text-start py-2">{tx('Learners', 'المتعلمون')}</th>
              <th className="text-start py-2">{tx('At risk', 'معرّضون للتعثر')}</th>
              <th className="text-start py-2">{tx('Open tasks', 'مهام مفتوحة')}</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id} className="border-b">
                <td className="py-2">
                  <button type="button" className="text-teal-700 underline" onClick={() => setPicked(r.id)}>
                    {isAr && r.program_title_ar ? r.program_title_ar : r.program_title_en} / {r.name}
                  </button>{' '}
                  <Badge variant="outline">{r.status}</Badge>{' '}
                  <Link to={`/admin/programs/${r.program}/cohorts/${r.id}`} className="text-teal-700 underline">
                    {t('b3.openCohort')}
                  </Link>
                </td>
                <td className="py-2">{r.learners}</td>
                <td className="py-2">{r.at_risk}</td>
                <td className="py-2">{r.open_tasks}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {picked !== null && dash.isLoading && <p>{tx('Loading...', 'جاري التحميل...')}</p>}
      {d && (
        <div className="space-y-8">
          <div className="flex justify-end">
            <button type="button" className="rounded border px-3 py-2" onClick={exportCsv}>
              {tx('Export CSV', 'تصدير CSV')}
            </button>
          </div>

          <section aria-label={tx('Funnel', 'مسار التقدّم')}>
            <h2 className="font-semibold mb-2">{tx('Funnel', 'مسار التقدّم')}</h2>
            <ul className="space-y-1">
              {d.funnel.map((f) => (
                <li key={f.key} className="flex gap-3">
                  <span className="w-48">{isAr ? f.label_ar : f.label_en}</span>
                  <span className="font-medium">{f.count}</span>
                </li>
              ))}
            </ul>
          </section>

          <section aria-label={tx('Learner states', 'حالات المتعلمين')}>
            <h2 className="font-semibold mb-2">{tx('Learner states', 'حالات المتعلمين')}</h2>
            <ul className="flex flex-wrap gap-2">
              {d.states.map((s) => (
                <li key={s.key}>
                  <Badge variant="outline">{(isAr ? s.label_ar : s.label_en) + ': ' + s.count}</Badge>
                </li>
              ))}
            </ul>
          </section>

          <section aria-label={tx('Progress', 'التقدّم')}>
            <h2 className="font-semibold mb-2">{tx('Progress', 'التقدّم')}</h2>
            <ul className="space-y-1">
              {d.progress.map((b) => (
                <li key={b.from} className="flex gap-3">
                  <span className="w-48" dir="ltr">{b.from === b.to ? `${b.from}%` : `${b.from}–${b.to}%`}</span>
                  <span className="font-medium">{b.count}</span>
                </li>
              ))}
            </ul>
          </section>

          <section aria-label={tx('Attendance', 'الحضور')}>
            <h2 className="font-semibold mb-2">{tx('Attendance', 'الحضور')}</h2>
            {d.attendance.length === 0 ? (
              <p>{tx('No sessions yet', 'لا توجد جلسات بعد')}</p>
            ) : (
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b">
                    <th className="text-start py-2">{tx('Session', 'الجلسة')}</th>
                    <th className="text-start py-2">{tx('Present', 'حاضر')}</th>
                    <th className="text-start py-2">{tx('Absent', 'غائب')}</th>
                    <th className="text-start py-2">{tx('Excused', 'بعذر')}</th>
                    <th className="text-start py-2">{tx('Not marked', 'غير مسجّل')}</th>
                    <th className="text-start py-2">{tx('Rate', 'النسبة')}</th>
                  </tr>
                </thead>
                <tbody>
                  {d.attendance.map((a) => (
                    <tr key={a.session} className="border-b">
                      <td className="py-2">{isAr && a.title_ar ? a.title_ar : a.title_en}</td>
                      <td className="py-2">{a.present}</td>
                      <td className="py-2">{a.absent}</td>
                      <td className="py-2">{a.excused}</td>
                      <td className="py-2">{a.unmarked}</td>
                      <td className="py-2" dir="ltr">{a.rate}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>

          <section aria-label={tx('At risk', 'معرّضون للتعثر')}>
            <h2 className="font-semibold mb-2">
              {tx('At risk', 'معرّضون للتعثر')} ({d.at_risk.open})
            </h2>
            <ul className="space-y-1">
              {d.at_risk.results.map((t) => (
                <li key={t.task}>
                  {tx('Learner', 'المتعلم')} #{t.user}: {isAr ? t.reason_ar : t.reason_en}
                </li>
              ))}
            </ul>
          </section>

          <section aria-label={tx('Materials', 'المواد')}>
            <h2 className="font-semibold mb-2">{tx('Materials', 'المواد')}</h2>
            <ul className="flex flex-wrap gap-2">
              {Object.entries(d.materials).map(([k, n]) => (
                <li key={k}>
                  <Badge variant="outline">
                    {(MATERIAL_LABELS[k] ? tx(...MATERIAL_LABELS[k]) : k) + ': ' + n}
                  </Badge>
                </li>
              ))}
            </ul>
          </section>
        </div>
      )}
    </div>
  );
}
