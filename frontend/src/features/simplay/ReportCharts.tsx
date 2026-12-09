import {
  Area, Bar, BarChart, ComposedChart, CartesianGrid, Line, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts';
import { useTranslation } from 'react-i18next';
import { usePrefersReducedMotion } from './KpiChart';
import type { V3Report } from './operateApi';

const finite = (n: unknown): n is number => typeof n === 'number' && Number.isFinite(n);

/** P25-A2-T2: bar reports (funnel, queue, P&L) and range reports (forecast bands). Charts stay left to right. */
export default function ReportCharts({ reports }: { reports: V3Report[] }) {
  const { t } = useTranslation();
  const reduced = usePrefersReducedMotion();
  if (reports.length === 0) return null;
  return (
    <section aria-labelledby="sim-reports-h" data-testid="report-charts">
      <h2 id="sim-reports-h" className="text-lg font-semibold">{t('simPlayV2.operate.dash.reports')}</h2>
      {reports.map((r) => {
        const rows = r.points
          .filter((p) => (r.kind === 'bars' ? finite(p.value) : finite(p.low) && finite(p.median) && finite(p.high)))
          .map((p) => ({ ...p, range: finite(p.low) && finite(p.high) ? [p.low, p.high] : undefined }));
        const label = t(r.kind === 'bars' ? 'simPlayV2.operate.dash.barLabel' : 'simPlayV2.operate.dash.bandLabel',
          { title: r.title });
        return (
          <figure key={r.id} dir="ltr" className="m-0 mt-3" role="img" aria-label={label} data-testid={`report-${r.id}`}>
            <figcaption className="text-sm">{r.title}</figcaption>
            {rows.length === 0 ? (
              <p role="status">{t('simPlayV2.operate.chartEmpty')}</p>
            ) : (
              <div style={{ width: '100%', height: 200 }}>
                <ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 600, height: 200 }}>
                  {r.kind === 'bars' ? (
                    <BarChart data={rows}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="label" />
                      <YAxis width={64} />
                      <Tooltip />
                      <Bar dataKey="value" fill="#2563eb" isAnimationActive={!reduced} />
                    </BarChart>
                  ) : (
                    <ComposedChart data={rows}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="label" />
                      <YAxis width={64} />
                      <Tooltip />
                      <Area type="monotone" dataKey="range" name={`${t('simPlayV2.operate.dash.low')} - ${t('simPlayV2.operate.dash.high')}`}
                        stroke="none" fill="#93c5fd" isAnimationActive={!reduced} />
                      <Line type="monotone" dataKey="median" name={t('simPlayV2.operate.dash.median')}
                        stroke="#1d4ed8" dot={false} isAnimationActive={!reduced} />
                    </ComposedChart>
                  )}
                </ResponsiveContainer>
              </div>
            )}
          </figure>
        );
      })}
    </section>
  );
}
