import { useTranslation } from 'react-i18next';
import type { DrillChart } from '@/api';

const W = 320;
const H = 180;
const PAD = { l: 36, r: 8, t: 8, b: 24 };
const COLORS = ['hsl(var(--primary))', 'hsl(var(--warning))', 'hsl(var(--success))'];

/** A bar or line chart drawn from server numbers. Gridlines carry the scale; bars carry no value labels. */
export default function ChartView({ chart }: { chart: DrillChart }) {
  const { t } = useTranslation();
  const all = chart.series.flatMap((s) => s.values);
  const max = Math.max(0, ...all);
  const min = Math.min(0, ...all);
  const span = max - min || 1;
  const plotW = W - PAD.l - PAD.r;
  const plotH = H - PAD.t - PAD.b;
  const y = (v: number) => PAD.t + plotH - ((v - min) / span) * plotH;
  const step = plotW / chart.labels.length;
  const ticks = [0, 1, 2, 3, 4].map((i) => min + (span * i) / 4);
  const barW = Math.max(4, (step * 0.7) / chart.series.length);
  const fmt = (v: number) => (Math.abs(v) >= 100 ? v.toFixed(0) : String(Math.round(v * 100) / 100));

  return (
    <figure dir="ltr" className="rounded-xl border border-border bg-card p-3" data-testid="drill-chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={t('practice.drill.chart')} className="w-full">
        {ticks.map((v) => (
          <g key={v}>
            <line x1={PAD.l} x2={W - PAD.r} y1={y(v)} y2={y(v)} stroke="currentColor" strokeOpacity={0.15} />
            <text x={PAD.l - 4} y={y(v) + 3} textAnchor="end" fontSize="9" fill="currentColor">
              {fmt(v)}
            </text>
          </g>
        ))}
        {chart.labels.map((label, i) => (
          <text key={i} x={PAD.l + step * i + step / 2} y={H - 8} textAnchor="middle" fontSize="9" fill="currentColor">
            {label}
          </text>
        ))}
        {chart.kind === 'bar'
          ? chart.series.map((s, si) =>
              s.values.map((v, i) => (
                <rect
                  key={`${si}-${i}`}
                  x={PAD.l + step * i + step * 0.15 + barW * si}
                  y={Math.min(y(v), y(0))}
                  width={barW}
                  height={Math.abs(y(v) - y(0))}
                  fill={COLORS[si % COLORS.length]}
                />
              )),
            )
          : chart.series.map((s, si) => (
              <polyline
                key={si}
                fill="none"
                stroke={COLORS[si % COLORS.length]}
                strokeWidth={2}
                points={s.values.map((v, i) => `${PAD.l + step * i + step / 2},${y(v)}`).join(' ')}
              />
            ))}
      </svg>
      <figcaption className="mt-1 flex flex-wrap gap-3 text-xs text-muted-foreground">
        {chart.series.map((s, si) => (
          <span key={si} className="inline-flex items-center gap-1">
            <span className="inline-block h-2 w-2 rounded-sm" style={{ background: COLORS[si % COLORS.length] }} />
            {s.name}
          </span>
        ))}
      </figcaption>
      <table className="sr-only">
        <caption>{t('practice.drill.chart')}</caption>
        <tbody>
          {chart.labels.map((label, i) => (
            <tr key={i}>
              <th scope="row">{label}</th>
              {chart.series.map((s, si) => (
                <td key={si}>{s.values[i]}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </figure>
  );
}
