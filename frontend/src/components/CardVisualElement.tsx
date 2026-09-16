import { useTranslation } from 'react-i18next';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
} from 'recharts';

/**
 * Optional visual element embedded in a Card's `details.visualElements`.
 * The content-generation engine decides, per card, whether to attach one —
 * this renderer is purely additive and degrades gracefully when data is
 * missing or malformed (renders nothing rather than crashing the player).
 *
 * Supported shapes (all optional, bilingual — the engine supplies the labels):
 *   { type: 'chart', chartType: 'bar'|'line'|'pie', title?, data: [{name, value}], series?: [{key,label,color}] }
 *   { type: 'table', title?, headers: string[], rows: string[][] }
 *   { type: 'diagram', title?, steps: [{ label, desc? }] }   // simple flow/sequence
 */

export interface VisualElement {
  type?: 'chart' | 'table' | 'diagram';
  chartType?: 'bar' | 'line' | 'pie';
  title?: string;
  // chart
  data?: Array<Record<string, unknown>>;
  series?: Array<{ key: string; label?: string; color?: string }>;
  xKey?: string;
  // table
  headers?: string[];
  rows?: string[][];
  // diagram
  steps?: Array<{ label: string; desc?: string }>;
}

const PALETTE = [
  'hsl(var(--primary))',
  'hsl(var(--info))',
  'hsl(var(--success))',
  'hsl(var(--warning))',
  '#8b5cf6',
  '#ec4899',
];

function isNonEmptyArray(v: unknown): v is unknown[] {
  return Array.isArray(v) && v.length > 0;
}

function ChartVisual({ el }: { el: VisualElement }) {
  if (!isNonEmptyArray(el.data)) return null;
  const data = el.data as Array<Record<string, unknown>>;
  const xKey = el.xKey || 'name';
  const series =
    isNonEmptyArray(el.series) && el.series
      ? el.series
      : [{ key: 'value', label: undefined, color: undefined }];

  const axisTick = { fill: 'hsl(var(--muted-foreground))', fontSize: 12 };

  if (el.chartType === 'pie') {
    const valueKey = series[0]?.key || 'value';
    return (
      <ResponsiveContainer width="100%" height={260}>
        <PieChart>
          <Pie
            data={data}
            dataKey={valueKey}
            nameKey={xKey}
            cx="50%"
            cy="50%"
            outerRadius={90}
            label
          >
            {data.map((_, i) => (
              <Cell key={i} fill={PALETTE[i % PALETTE.length]} />
            ))}
          </Pie>
          <Tooltip />
          <Legend />
        </PieChart>
      </ResponsiveContainer>
    );
  }

  if (el.chartType === 'line') {
    return (
      <ResponsiveContainer width="100%" height={260}>
        <LineChart data={data} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
          <XAxis dataKey={xKey} tick={axisTick} stroke="hsl(var(--border))" />
          <YAxis tick={axisTick} stroke="hsl(var(--border))" />
          <Tooltip />
          {series.length > 1 && <Legend />}
          {series.map((s, i) => (
            <Line
              key={s.key}
              type="monotone"
              dataKey={s.key}
              name={s.label || s.key}
              stroke={s.color || PALETTE[i % PALETTE.length]}
              strokeWidth={2}
              dot={{ r: 3 }}
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    );
  }

  // default: bar
  return (
    <ResponsiveContainer width="100%" height={260}>
      <BarChart data={data} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
        <XAxis dataKey={xKey} tick={axisTick} stroke="hsl(var(--border))" />
        <YAxis tick={axisTick} stroke="hsl(var(--border))" />
        <Tooltip />
        {series.length > 1 && <Legend />}
        {series.map((s, i) => (
          <Bar
            key={s.key}
            dataKey={s.key}
            name={s.label || s.key}
            fill={s.color || PALETTE[i % PALETTE.length]}
            radius={[4, 4, 0, 0]}
          />
        ))}
      </BarChart>
    </ResponsiveContainer>
  );
}

function TableVisual({ el }: { el: VisualElement }) {
  if (!isNonEmptyArray(el.rows)) return null;
  const headers = el.headers || [];
  const rows = el.rows as string[][];
  return (
    <div className="overflow-x-auto rounded-lg border border-border">
      <table className="w-full text-sm">
        {headers.length > 0 && (
          <thead>
            <tr className="bg-muted/50">
              {headers.map((h, i) => (
                <th key={i} className="px-3 py-2 text-start font-semibold text-foreground border-b border-border">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
        )}
        <tbody>
          {rows.map((row, ri) => (
            <tr key={ri} className="even:bg-muted/20">
              {row.map((cell, ci) => (
                <td key={ci} className="px-3 py-2 text-muted-foreground border-b border-border/60 align-top">
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function DiagramVisual({ el }: { el: VisualElement }) {
  if (!isNonEmptyArray(el.steps)) return null;
  const steps = el.steps as Array<{ label: string; desc?: string }>;
  return (
    <ol className="space-y-2">
      {steps.map((s, i) => (
        <li key={i} className="flex items-start gap-3 rounded-lg border border-border bg-muted/20 p-3">
          <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-primary/10 text-xs font-bold text-primary">
            {i + 1}
          </span>
          <div className="min-w-0">
            <p className="text-sm font-medium text-foreground">{s.label}</p>
            {s.desc && <p className="mt-0.5 text-xs text-muted-foreground leading-relaxed">{s.desc}</p>}
          </div>
        </li>
      ))}
    </ol>
  );
}

export default function CardVisualElement({ element }: { element: unknown }) {
  const { t } = useTranslation();
  if (!element || typeof element !== 'object') return null;
  const el = element as VisualElement;

  let body: JSX.Element | null = null;
  if (el.type === 'chart') body = <ChartVisual el={el} />;
  else if (el.type === 'table') body = <TableVisual el={el} />;
  else if (el.type === 'diagram') body = <DiagramVisual el={el} />;

  if (!body) return null;

  return (
    <div className="border border-border rounded-xl overflow-hidden">
      <div className="bg-muted/40 px-4 py-2.5 flex items-center gap-2">
        <span className="text-primary" aria-hidden="true">📊</span>
        <span className="font-semibold text-sm text-foreground">
          {el.title || t('player.modal.visual', 'Visual')}
        </span>
      </div>
      <div className="px-4 py-4">{body}</div>
    </div>
  );
}
