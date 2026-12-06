import { useEffect, useState } from 'react';
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

export function usePrefersReducedMotion(): boolean {
  const [reduced, setReduced] = useState(
    () => typeof window !== 'undefined' && !!window.matchMedia?.('(prefers-reduced-motion: reduce)').matches,
  );
  useEffect(() => {
    const mq = window.matchMedia?.('(prefers-reduced-motion: reduce)');
    if (!mq?.addEventListener) return;
    const on = () => setReduced(mq.matches);
    mq.addEventListener('change', on);
    return () => mq.removeEventListener('change', on);
  }, []);
  return reduced;
}

export const formatNumber = (n: number | null | undefined, lang = 'en') =>
  typeof n === 'number' && Number.isFinite(n)
    ? new Intl.NumberFormat(lang, { maximumFractionDigits: 2 }).format(n)
    : '-';

interface Props {
  name: string;
  ticks: number[];
  values: (number | null)[];
  lang?: string;
  emptyText: string;
  label: string;
}

/** One line chart. The wrapper is dir="ltr" so numbers and axes read left to right inside RTL pages. */
export default function KpiChart({ name, ticks, values, lang = 'en', emptyText, label }: Props) {
  const reduced = usePrefersReducedMotion();
  const data = ticks.map((t, i) => ({ tick: t, value: values[i] ?? null }));
  const last = values.length ? values[values.length - 1] : null;
  return (
    <figure dir="ltr" className="m-0" aria-label={label} data-testid="kpi-chart">
      <figcaption className="text-sm">
        {name}: <bdi dir="ltr">{formatNumber(last, lang)}</bdi>
      </figcaption>
      {data.length === 0 ? (
        <p role="status">{emptyText}</p>
      ) : (
        <div style={{ width: '100%', height: 220 }}>
          <ResponsiveContainer width="100%" height="100%" initialDimension={{ width: 600, height: 220 }}>
            <LineChart data={data} margin={{ top: 8, right: 8, bottom: 8, left: 8 }}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="tick" />
              <YAxis width={64} />
              <Tooltip />
              <Line type="monotone" dataKey="value" name={name} stroke="#2563eb" dot={false}
                isAnimationActive={!reduced} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </figure>
  );
}
