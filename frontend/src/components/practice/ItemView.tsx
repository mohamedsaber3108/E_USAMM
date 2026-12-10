import { useRef, useState, type FormEvent } from 'react';
import { useTranslation } from 'react-i18next';
import { CheckCircle2, Lightbulb, XCircle } from 'lucide-react';
import { drillApi, type DrillInstance, type DrillResult, type DrillSubmission } from '@/api';
import { Button } from '@/components/ui/button';
import ChartView from './ChartView';
import HotspotInput from './HotspotInput';
import McqInput from './McqInput';
import MultiSelectInput from './MultiSelectInput';
import NumericInput from './NumericInput';
import ExpressionInput from './ExpressionInput';
import SqlInput from './SqlInput';
import TextOutputInput from './TextOutputInput';

function newKey(): string {
  const c = globalThis.crypto;
  if (c && typeof c.randomUUID === 'function') return c.randomUUID();
  return `k${Date.now().toString(36)}${Math.random().toString(36).slice(2, 12)}`;
}

interface Props {
  instance: DrillInstance;
  onNext: () => void;
}

export default function ItemView({ instance, onNext }: Props) {
  const { t } = useTranslation();
  const [choice, setChoice] = useState('');
  const [selected, setSelected] = useState<string[]>([]);
  const [num, setNum] = useState('');
  const [unit, setUnit] = useState('');
  const [output, setOutput] = useState('');
  const [sql, setSql] = useState('');
  const [expr, setExpr] = useState('');
  const [hints, setHints] = useState<string[]>([]);
  const [hintsLeft, setHintsLeft] = useState(instance.hints_total);
  const [worked, setWorked] = useState<string | null>(null);
  const [result, setResult] = useState<DrillResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  // One key per try. A retry after a network error reuses it, so XP is paid once.
  const key = useRef<string | null>(null);
  const started = useRef(Date.now());

  const inputs = instance.inputs;
  const done = !!result?.correct || worked !== null;
  const locked = busy || done;

  const submission = (): DrillSubmission | null => {
    if (inputs.type === 'single_choice') return choice ? { choice } : null;
    if (inputs.type === 'multi_choice' || inputs.type === 'hotspots') return selected.length ? { selected } : null;
    if (inputs.type === 'number') {
      if (!num.trim()) return null;
      return inputs.has_unit ? { value: num, unit } : { value: num };
    }
    if (inputs.type === 'text_output') return output.trim() ? { output } : null;
    if (inputs.type === 'sql_query') return sql.trim() ? { sql } : null;
    if (inputs.type === 'expression') return expr.trim() ? { expression: expr } : null;
    return null;
  };
  const sub = submission();

  const run = async (fn: () => Promise<void>) => {
    setBusy(true);
    setError('');
    try {
      await fn();
    } catch {
      setError(t('practice.drill.error'));
    } finally {
      setBusy(false);
    }
  };

  const onSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (!sub || locked) return;
    if (!key.current) key.current = newKey();
    void run(async () => {
      const res = (
        await drillApi.attempt(
          instance.id,
          { submission: sub, time_spent_ms: Math.min(Date.now() - started.current, 3_600_000) },
          key.current as string,
        )
      ).data;
      key.current = null;
      setResult(res);
      if (res.worked_solution) setWorked(res.worked_solution);
    });
  };

  const onHint = () =>
    run(async () => {
      const h = (await drillApi.hint(instance.id)).data;
      setHints((prev) => [...prev, h.hint]);
      setHintsLeft(h.hints_left);
    });

  const onReveal = () =>
    run(async () => {
      const r = (await drillApi.reveal(instance.id)).data;
      setWorked(r.worked_solution);
    });

  const tryAgain = () => setResult(null);

  return (
    <form onSubmit={onSubmit} className="space-y-4" data-testid="drill-item" aria-busy={busy}>
      <div>
        <h2 className="text-lg font-bold text-foreground">{instance.title}</h2>
        <p className="mt-2 whitespace-pre-line rounded-xl border border-border bg-muted/30 p-4 text-sm leading-relaxed text-foreground/90">
          {instance.stem}
        </p>
      </div>

      {inputs.type === 'number' && inputs.chart && <ChartView chart={inputs.chart} />}
      {inputs.type === 'single_choice' && inputs.log && (
        <pre
          dir="ltr"
          tabIndex={0}
          aria-label={t('practice.drill.log')}
          data-testid="drill-log"
          className="max-h-64 overflow-auto whitespace-pre-wrap rounded-xl border border-border bg-muted/40 p-3 text-xs"
        >
          {inputs.log}
        </pre>
      )}
      {inputs.type === 'hotspots' && (
        <HotspotInput regions={inputs.regions} value={selected} onChange={setSelected} disabled={locked} />
      )}
      {inputs.type === 'single_choice' && (
        <McqInput options={inputs.options} value={choice} onChange={setChoice} disabled={locked} />
      )}
      {inputs.type === 'multi_choice' && (
        <MultiSelectInput options={inputs.options} value={selected} onChange={setSelected} disabled={locked} />
      )}
      {inputs.type === 'number' && (
        <NumericInput
          value={num}
          unit={unit}
          hasUnit={inputs.has_unit}
          onChange={(v, u) => {
            setNum(v);
            setUnit(u);
          }}
          disabled={locked}
        />
      )}
      {inputs.type === 'text_output' && <TextOutputInput value={output} onChange={setOutput} disabled={locked} />}
      {inputs.type === 'sql_query' && (
        <SqlInput schema={inputs.schema} value={sql} onChange={setSql} disabled={locked} />
      )}
      {inputs.type === 'expression' && (
        <ExpressionInput variables={inputs.variables} value={expr} onChange={setExpr} disabled={locked} />
      )}
      {inputs.type === 'unsupported' && <p className="text-sm text-warning">{t('practice.drill.unsupported')}</p>}

      {hints.length > 0 && (
        <ul className="space-y-1" aria-label={t('practice.drill.hints')}>
          {hints.map((h, i) => (
            <li key={i} className="flex items-start gap-2 rounded-lg bg-warning/10 p-2 text-sm text-foreground">
              <Lightbulb className="mt-0.5 h-4 w-4 shrink-0 text-warning" aria-hidden="true" />
              <span>{h}</span>
            </li>
          ))}
        </ul>
      )}

      {result && (
        <div
          role="status"
          data-testid="drill-feedback"
          className={`rounded-xl border p-4 ${result.correct ? 'border-success/40 bg-success/5' : 'border-warning/40 bg-warning/5'}`}
        >
          <p className="flex items-center gap-2 font-semibold text-foreground">
            {result.correct ? (
              <CheckCircle2 className="h-5 w-5 text-success" aria-hidden="true" />
            ) : (
              <XCircle className="h-5 w-5 text-warning" aria-hidden="true" />
            )}
            {result.message}
          </p>
          {result.xp_awarded > 0 && (
            <p className="mt-2 text-sm font-medium text-primary">
              +{result.xp_awarded} {t('practice.xp')}
            </p>
          )}
        </div>
      )}

      {worked !== null && (
        <div data-testid="drill-worked" className="rounded-xl border border-border bg-card p-4">
          <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">{t('practice.drill.worked')}</p>
          <p className="mt-1 whitespace-pre-line text-sm leading-relaxed text-foreground/90">{worked}</p>
        </div>
      )}

      {error && (
        <p role="alert" className="text-sm text-destructive">
          {error}
        </p>
      )}

      <div className="flex flex-wrap gap-2">
        {!done && !result && (
          <Button type="submit" disabled={!sub || busy}>
            {busy ? t('practice.drill.checking') : t('practice.drill.submit')}
          </Button>
        )}
        {!done && result && (
          <Button type="button" variant="outline" onClick={tryAgain}>
            {t('practice.tryAgain')}
          </Button>
        )}
        {!done && (
          <Button type="button" variant="outline" onClick={onHint} disabled={busy || hintsLeft <= 0}>
            {t('practice.drill.hint')}
          </Button>
        )}
        {!done && (
          <Button type="button" variant="outline" onClick={onReveal} disabled={busy}>
            {t('practice.drill.reveal')}
          </Button>
        )}
        {done && (
          <Button type="button" onClick={onNext}>
            {t('practice.drill.next')}
          </Button>
        )}
      </div>
    </form>
  );
}
