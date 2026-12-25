import { useState, type FormEvent } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import client from '@/api/client';

// Funnels and activity heatmap (P20-A1, WG-6). Staff only. Reads the two C2 endpoints that exist:
//   GET /analytics/admin/funnel/   and   GET /analytics/admin/heatmap/   (optional from, to; at most 90 days)
// Both answer 404 while OPS_SEGMENTS_ENABLED is off, and 403 without analytics.report.view.
// Aggregates only: no learner id, name or email. The server hides a number built from fewer than
// min_group learners (null); this page shows it as a dash with a note and never guesses it.
// The heatmap is ONE table: coloured cells hold the real numbers, so screen readers and keyboard users get the same data.
// shortcut: drop-off is worked out here from the two visible step counts. When either is hidden it shows a dash.

interface FunnelStep {
  step: string;
  count: number | null;
  rate_of_signup: number | null;
  suppressed: boolean;
}
interface FunnelData {
  from: string;
  to: string;
  min_group: number;
  steps: FunnelStep[];
  returned?: Record<'d7' | 'd30', { eligible: number | null; count: number | null; rate: number | null; suppressed: boolean }>;
}
interface HeatmapData {
  from: string;
  to: string;
  min_group: number;
  weekdays: string[];
  grid: (number | null)[][];
  suppressed_cells: number;
}

const MAX_DAYS = 90;
const DAY_KEYS = ['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'] as const;
const STEP_KEYS = ['signup', 'activation', 'first_card', 'first_lesson', 'course_complete'] as const;
const statusOf = (e: unknown) => (e as { response?: { status?: number } } | null)?.response?.status;
const inputCls = 'rounded-md border border-gray-300 dark:border-gray-600 bg-transparent px-3 py-2 text-sm';
const btnCls = 'rounded-md border border-gray-300 dark:border-gray-600 px-3 py-2 text-sm font-medium disabled:opacity-50';

interface Range {
  from: string;
  to: string;
}

function useAdminGet<T>(key: string, path: string, range: Range) {
  const params = range.from && range.to ? { from: range.from, to: range.to } : undefined;
  return useQuery({
    queryKey: [key, range.from, range.to],
    queryFn: async () => (await client.get<T>(path, params ? { params } : undefined)).data,
    retry: false,
    refetchOnWindowFocus: false, // two live uncached queries; refetch only when staff press Show
  });
}

/** '' when the range is fine, else the i18n key of the problem. Empty on both sides means the server default. */
function rangeProblem(from: string, to: string): string {
  if (!from && !to) return '';
  if (!from || !to) return 'adminFunnels.rangeBoth';
  const a = Date.parse(`${from}T00:00:00Z`);
  const b = Date.parse(`${to}T00:00:00Z`);
  if (Number.isNaN(a) || Number.isNaN(b)) return 'adminFunnels.rangeBoth';
  if (a > b) return 'adminFunnels.rangeOrder';
  if ((b - a) / 86400000 + 1 > MAX_DAYS) return 'adminFunnels.rangeLong';
  return '';
}

export default function AdminFunnels() {
  const { t, i18n } = useTranslation();
  const [draft, setDraft] = useState<Range>({ from: '', to: '' });
  const [range, setRange] = useState<Range>({ from: '', to: '' });
  const [problem, setProblem] = useState('');
  const funnel = useAdminGet<FunnelData>('admin-funnel', '/analytics/admin/funnel/', range);
  const heatmap = useAdminGet<HeatmapData>('admin-heatmap', '/analytics/admin/heatmap/', range);
  const nf = new Intl.NumberFormat(i18n.language);
  const pf = new Intl.NumberFormat(i18n.language, { style: 'percent', maximumFractionDigits: 1 });

  const apply = (e: FormEvent) => {
    e.preventDefault();
    const p = rangeProblem(draft.from, draft.to);
    setProblem(p);
    if (!p) setRange(draft);
  };

  const minGroup = funnel.data?.min_group ?? heatmap.data?.min_group ?? 5;
  const hiddenNote = t('adminFunnels.hiddenSmall', { count: minGroup });
  const dash = (
    <span title={hiddenNote}>
      <span aria-hidden="true">—</span>
      <span className="sr-only">{t('adminFunnels.hidden')}</span>
    </span>
  );

  // Static t() calls only: the admin i18n gate (G2) rejects keys built at run time.
  const stepLabels: Record<string, string> = {
    signup: t('adminFunnels.step.signup'),
    activation: t('adminFunnels.step.activation'),
    first_card: t('adminFunnels.step.first_card'),
    first_lesson: t('adminFunnels.step.first_lesson'),
    course_complete: t('adminFunnels.step.course_complete'),
  };
  const dayLabels: Record<string, string> = {
    mon: t('adminFunnels.day.mon'),
    tue: t('adminFunnels.day.tue'),
    wed: t('adminFunnels.day.wed'),
    thu: t('adminFunnels.day.thu'),
    fri: t('adminFunnels.day.fri'),
    sat: t('adminFunnels.day.sat'),
    sun: t('adminFunnels.day.sun'),
  };
  const problemLabels: Record<string, string> = {
    'adminFunnels.rangeBoth': t('adminFunnels.rangeBoth', { days: MAX_DAYS }),
    'adminFunnels.rangeOrder': t('adminFunnels.rangeOrder', { days: MAX_DAYS }),
    'adminFunnels.rangeLong': t('adminFunnels.rangeLong', { days: MAX_DAYS }),
  };
  const stepName = (k: string) => (STEP_KEYS as readonly string[]).includes(k) ? stepLabels[k] : k;
  const statuses = [statusOf(funnel.error), statusOf(heatmap.error)];
  const loading = funnel.isLoading || heatmap.isLoading;

  let notice: string | null = null;
  let isAlert = false;
  if (statuses.includes(404)) notice = t('adminFunnels.off');
  else if (statuses.includes(403) || statuses.includes(401)) notice = t('adminFunnels.forbidden');
  else if (statuses.includes(400)) { notice = t('adminFunnels.badRange'); isAlert = true; }

  const funnelSection = () => {
    if (funnel.isLoading) return <p role="status">{t('adminFunnels.loading')}</p>;
    if (funnel.isError || !funnel.data) return <p role="alert">{t('adminFunnels.error')}</p>;
    // A count of 1 to 4 is shown as a dash even if the server sent it (totals only, small groups hidden).
    const minG = funnel.data.min_group;
    const steps = funnel.data.steps.map((s) =>
      s.count !== null && s.count > 0 && s.count < minG ? { ...s, count: null, rate_of_signup: null, suppressed: true } : s,
    );
    if (steps.length === 0 || steps[0].count === 0) return <p>{t('adminFunnels.emptyFunnel')}</p>;
    if (steps[0].count === null) return <p>{t('adminFunnels.fewSignups', { count: minG })}</p>;
    const anyHidden = steps.some((s) => s.suppressed);
    return (
      <>
        <p className="text-sm text-muted-foreground mb-2">{t('adminFunnels.range', { from: funnel.data.from, to: funnel.data.to })}</p>
        <table className="w-full text-sm">
          <caption className="sr-only">{t('adminFunnels.funnelTitle')}</caption>
          <thead>
            <tr className="border-b">
              <th scope="col" className="text-start py-2">{t('adminFunnels.colStep')}</th>
              <th scope="col" className="text-start py-2">{t('adminFunnels.colLearners')}</th>
              <th scope="col" className="text-start py-2">{t('adminFunnels.colShare')}</th>
              <th scope="col" className="text-start py-2">{t('adminFunnels.colDrop')}</th>
            </tr>
          </thead>
          <tbody>
            {steps.map((s, i) => {
              const prev = i > 0 ? steps[i - 1].count : null;
              const lost = prev !== null && s.count !== null ? prev - s.count : null;
              return (
                <tr key={s.step} className="border-b">
                  <th scope="row" className="py-2 text-start font-normal">{stepName(s.step)}</th>
                  <td className="py-2">
                    {s.count === null ? dash : nf.format(s.count)}
                    {s.rate_of_signup !== null && (
                      <div aria-hidden="true" className="mt-1 h-1.5 rounded bg-blue-100 dark:bg-blue-950">
                        <div className="h-1.5 rounded bg-blue-600" style={{ width: `${Math.round(s.rate_of_signup * 100)}%` }} />
                      </div>
                    )}
                  </td>
                  <td className="py-2">{s.rate_of_signup === null ? dash : pf.format(s.rate_of_signup)}</td>
                  <td className="py-2">
                    {i === 0 ? t('adminFunnels.startStep')
                      : lost === null || !prev ? dash
                      : t('adminFunnels.lost', { n: nf.format(lost), pct: pf.format(lost / prev) })}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {funnel.data.returned && (() => {
          const rateText = (r: number | null) => (r === null ? dash : pf.format(r));
          return (
          <p className="mt-3 flex gap-4 text-sm text-muted-foreground" data-testid="funnel-returned">
            <span>{t('adminFunnels.returned_d7', { value: rateText(funnel.data.returned.d7.rate) })}</span>
            <span>{t('adminFunnels.returned_d30', { value: rateText(funnel.data.returned.d30.rate) })}</span>
          </p>
          );
        })()}
        <p className="text-sm text-muted-foreground mt-2">{t('adminFunnels.dropNote')}</p>
        {anyHidden && <p className="text-sm text-muted-foreground mt-2">{t('adminFunnels.hiddenSteps', { count: minGroup })}</p>}
      </>
    );
  };

  const heatmapSection = () => {
    if (heatmap.isLoading) return <p role="status">{t('adminFunnels.loading')}</p>;
    if (heatmap.isError || !heatmap.data) return <p role="alert">{t('adminFunnels.error')}</p>;
    const { grid, suppressed_cells: hiddenCells } = heatmap.data;
    const values = grid.flat();
    if (values.every((v) => v === 0 || v === null) && hiddenCells === 0) return <p>{t('adminFunnels.emptyHeatmap')}</p>;
    const max = Math.max(1, ...values.map((v) => v ?? 0));
    return (
      <>
        <p className="text-sm text-muted-foreground mb-2">
          {t('adminFunnels.heatmapNote', { from: heatmap.data.from, to: heatmap.data.to })}
        </p>
        <p className="text-sm font-medium mb-1">{t('adminFunnels.hoursAxis')}</p>
        {/* Hours run left to right in both languages, so the grid stays LTR; the focusable wrapper lets the keyboard scroll it. */}
        <div className="overflow-x-auto" dir="ltr" tabIndex={0} role="group" aria-label={t('adminFunnels.heatmapTitle')}>
          <table className="text-xs">
            <caption className="sr-only">{t('adminFunnels.heatmapCaption')}</caption>
            <thead>
              <tr>
                <td />
                {Array.from({ length: 24 }, (_, h) => (
                  <th key={h} scope="col" className="px-1 font-normal" aria-label={t('adminFunnels.hourOf', { h: nf.format(h) })}>{nf.format(h)}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {grid.map((row, d) => (
                <tr key={d}>
                  <th scope="row" className="pe-2 text-start font-normal">{dayLabels[DAY_KEYS[d]]}</th>
                  {row.map((v, h) => (
                    <td
                      key={h}
                      className="min-w-6 h-6 border text-center"
                      style={{ background: v ? `rgba(37, 99, 235, ${Math.min(0.5, Math.max(0.08, (v / max) * 0.5))})` : undefined }}
                    >
                      {v === null ? dash : nf.format(v)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="text-sm text-muted-foreground mt-2">
          {hiddenCells > 0 ? t('adminFunnels.hiddenCells', { count: hiddenCells, min: minGroup }) : t('adminFunnels.noHiddenCells')}
        </p>
      </>
    );
  };

  return (
    <div className="container mx-auto px-4 py-8" dir={i18n.dir()}>
      <SEO title={t('adminFunnels.title')} description={t('adminFunnels.title')} url="/admin/ops/funnels" />
      <h1 className="text-2xl font-bold">{t('adminFunnels.title')}</h1>
      <p className="text-sm text-muted-foreground mb-4">{t('adminFunnels.subtitle')}</p>

      <form onSubmit={apply} className="mb-6 flex flex-wrap items-end gap-3" aria-label={t('adminFunnels.rangeTitle')}>
        <label className="text-sm">
          {t('adminFunnels.from')}
          <input type="date" className={`${inputCls} block`} value={draft.from} onChange={(e) => setDraft((p) => ({ ...p, from: e.target.value }))} />
        </label>
        <label className="text-sm">
          {t('adminFunnels.to')}
          <input type="date" className={`${inputCls} block`} value={draft.to} onChange={(e) => setDraft((p) => ({ ...p, to: e.target.value }))} />
        </label>
        <button type="submit" className={btnCls}>{t('adminFunnels.apply')}</button>
        <p className="w-full text-xs text-muted-foreground">{t('adminFunnels.rangeHelp', { days: MAX_DAYS })}</p>
        {problem && <p className="w-full text-sm" role="alert">{problemLabels[problem]}</p>}
      </form>

      {loading ? (
        <p role="status">{t('adminFunnels.loading')}</p>
      ) : notice ? (
        <p role={isAlert ? 'alert' : undefined}>{notice}</p>
      ) : (
        <>
          <section className="mb-8" aria-labelledby="funnels-funnel">
            <h2 id="funnels-funnel" className="text-lg font-semibold mb-2">{t('adminFunnels.funnelTitle')}</h2>
            {funnelSection()}
          </section>
          <section aria-labelledby="funnels-heatmap">
            <h2 id="funnels-heatmap" className="text-lg font-semibold mb-2">{t('adminFunnels.heatmapTitle')}</h2>
            {heatmapSection()}
          </section>
        </>
      )}
    </div>
  );
}
