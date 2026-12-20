import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import client from '@/api/client';

// Segments, funnel and activity heatmap (P20-A1, WG-2). Staff only; every API answers 404 while
// OPS_SEGMENTS_ENABLED is off. Counts only: no learner id, name or email is ever shown here.
// A number the API hides (fewer than min_group learners) shows as a dash with a note.

interface SegmentRow {
  id: number;
  name: string;
  is_system: boolean;
  count: number | null;
  suppressed: boolean;
  invalid: boolean;
}
interface SegmentsData {
  min_group: number;
  results: SegmentRow[];
  not_available: { kind: string }[];
}
interface FunnelData {
  from: string;
  to: string;
  steps: { step: string; count: number | null; rate_of_signup: number | null; suppressed: boolean }[];
}
interface HeatmapData {
  from: string;
  to: string;
  grid: (number | null)[][];
  suppressed_cells: number;
}

const statusOf = (e: unknown) => (e as { response?: { status?: number } } | null)?.response?.status;

function useAdminGet<T>(key: string, path: string) {
  return useQuery({ queryKey: [key], queryFn: async () => (await client.get<T>(path)).data, retry: false });
}

export default function AdminSegments() {
  const { t, i18n } = useTranslation();
  const segments = useAdminGet<SegmentsData>('admin-segments', '/analytics/admin/segments/');
  const funnel = useAdminGet<FunnelData>('admin-funnel', '/analytics/admin/funnel/');
  const heatmap = useAdminGet<HeatmapData>('admin-heatmap', '/analytics/admin/heatmap/');
  const nf = new Intl.NumberFormat(i18n.language);

  const stepNames: Record<string, string> = {
    signup: t('adminSegments.stepSignup'),
    activation: t('adminSegments.stepActivation'),
    first_card: t('adminSegments.stepFirstCard'),
    first_lesson: t('adminSegments.stepFirstLesson'),
    course_complete: t('adminSegments.stepCourseComplete'),
  };
  const missingNames: Record<string, string> = {
    email_opened_or_clicked: t('adminSegments.naEmail'),
    stuck_on_lesson: t('adminSegments.naStuck'),
    churn_risk_score: t('adminSegments.naChurn'),
    never_paid_after_trial: t('adminSegments.naTrial'),
  };
  const days = [
    t('adminSegments.dayMon'), t('adminSegments.dayTue'), t('adminSegments.dayWed'), t('adminSegments.dayThu'),
    t('adminSegments.dayFri'), t('adminSegments.daySat'), t('adminSegments.daySun'),
  ];

  const status = statusOf(segments.error);
  const dash = <span title={t('adminSegments.hiddenSmall', { count: segments.data?.min_group ?? 5 })}>—</span>;

  let body;
  if (segments.isLoading) body = <p>{t('adminSegments.loading')}</p>;
  else if (status === 404) body = <p>{t('adminSegments.off')}</p>;
  else if (status === 403 || status === 401) body = <p>{t('adminSegments.forbidden')}</p>;
  else if (segments.isError) body = <p role="alert">{t('adminSegments.error')}</p>;
  else {
    const rows = segments.data?.results ?? [];
    const max = Math.max(1, ...(heatmap.data?.grid.flat().map((v) => v ?? 0) ?? [0]));
    body = (
      <>
        <section className="mb-8">
          <h2 className="text-lg font-semibold mb-2">{t('adminSegments.listTitle')}</h2>
          {rows.length === 0 ? (
            <p>{t('adminSegments.empty')}</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b">
                  <th className="text-start py-2">{t('adminSegments.colName')}</th>
                  <th className="text-start py-2">{t('adminSegments.colLearners')}</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.id} className="border-b">
                    <td className="py-2">
                      {r.name}
                      {r.is_system && <span className="ms-2 text-xs text-muted-foreground">{t('adminSegments.system')}</span>}
                    </td>
                    <td className="py-2">
                      {r.invalid ? (
                        <span role="alert">{t('adminSegments.invalid')}</span>
                      ) : r.count === null ? (
                        dash
                      ) : (
                        nf.format(r.count)
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          {(segments.data?.not_available.length ?? 0) > 0 && (
            <p className="text-sm text-muted-foreground mt-2">
              {t('adminSegments.notAvailable', {
                list: segments.data!.not_available.map((n) => missingNames[n.kind] ?? n.kind).join(t('adminSegments.listSeparator')),
              })}
            </p>
          )}
        </section>

        <section className="mb-8">
          <h2 className="text-lg font-semibold mb-2">{t('adminSegments.funnelTitle')}</h2>
          {funnel.isLoading ? (
            <p>{t('adminSegments.loading')}</p>
          ) : funnel.isError || !funnel.data ? (
            <p role="alert">{t('adminSegments.error')}</p>
          ) : (
            <>
              <p className="text-sm text-muted-foreground mb-2">
                {t('adminSegments.range', { from: funnel.data.from, to: funnel.data.to })}
              </p>
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b">
                    <th className="text-start py-2">{t('adminSegments.colStep')}</th>
                    <th className="text-start py-2">{t('adminSegments.colLearners')}</th>
                    <th className="text-start py-2">{t('adminSegments.colRate')}</th>
                  </tr>
                </thead>
                <tbody>
                  {funnel.data.steps.map((s) => (
                    <tr key={s.step} className="border-b">
                      <td className="py-2">{stepNames[s.step] ?? s.step}</td>
                      <td className="py-2">{s.count === null ? dash : nf.format(s.count)}</td>
                      <td className="py-2">
                        {s.rate_of_signup === null ? dash : new Intl.NumberFormat(i18n.language, { style: 'percent' }).format(s.rate_of_signup)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </>
          )}
        </section>

        <section>
          <h2 className="text-lg font-semibold mb-2">{t('adminSegments.heatmapTitle')}</h2>
          {heatmap.isLoading ? (
            <p>{t('adminSegments.loading')}</p>
          ) : heatmap.isError || !heatmap.data ? (
            <p role="alert">{t('adminSegments.error')}</p>
          ) : (
            <>
              <p className="text-sm text-muted-foreground mb-2">{t('adminSegments.heatmapNote')}</p>
              <div className="overflow-x-auto" dir="ltr">
                <table className="text-xs" aria-label={t('adminSegments.heatmapTitle')}>
                  <tbody>
                    {heatmap.data.grid.map((row, d) => (
                      <tr key={d}>
                        <th scope="row" className="pe-2 text-start font-normal">{days[d]}</th>
                        {row.map((v, h) => (
                          <td
                            key={h}
                            title={`${days[d]} ${h}:00 — ${v === null ? '—' : nf.format(v)}`}
                            className="w-5 h-5 border text-center"
                            style={{ background: v ? `rgba(37, 99, 235, ${Math.max(0.1, v / max)})` : undefined }}
                          />
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {heatmap.data.suppressed_cells > 0 && (
                <p className="text-sm text-muted-foreground mt-2">
                  {t('adminSegments.hiddenCells', { count: heatmap.data.suppressed_cells })}
                </p>
              )}
            </>
          )}
        </section>
      </>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8" dir={i18n.dir()}>
      <SEO title={t('adminSegments.title')} description={t('adminSegments.title')} url="/admin/ops/segments" />
      <h1 className="text-2xl font-bold">{t('adminSegments.title')}</h1>
      <p className="text-sm text-muted-foreground mb-4">{t('adminSegments.subtitle')}</p>
      {body}
    </div>
  );
}
