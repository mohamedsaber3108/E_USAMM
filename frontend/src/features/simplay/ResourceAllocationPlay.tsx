import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { ResourceView } from './kindsApi';

interface Props {
  view: ResourceView;
  budget: number;
  busy: boolean;
  onSubmit: (allocations: Record<string, number>) => void;
}

// One slider (and number box) per team. The learner cannot submit a total over the budget.
export default function ResourceAllocationPlay({ view, budget, busy, onSubmit }: Props) {
  const { t } = useTranslation();
  const [values, setValues] = useState<Record<string, number>>(() =>
    Object.fromEntries(view.categories.map((c) => [c.id, c.min])));
  const total = Object.values(values).reduce((a, b) => a + b, 0);
  const left = budget - total;
  const set = (id: string, raw: string, min: number, max: number) => {
    const n = Math.round(Number(raw));
    setValues((v) => ({ ...v, [id]: Number.isFinite(n) ? Math.min(max, Math.max(min, n)) : min }));
  };

  return (
    <section aria-labelledby="kind-alloc" data-testid="kind-alloc">
      <h2 id="kind-alloc" className="text-lg font-bold">{t('simKinds.alloc.budget', { total: budget })}</h2>
      <p className="text-sm text-muted-foreground">{t('simKinds.alloc.hint')}</p>
      <p role="status" className="mt-2 font-semibold" data-testid="kind-alloc-left">
        {left >= 0 ? t('simKinds.alloc.left', { left }) : t('simKinds.alloc.over', { n: -left })}
      </p>
      <ul className="mt-3 grid gap-3 md:grid-cols-2">
        {view.categories.map((c) => (
          <li key={c.id} className="rounded-2xl border border-border/60 bg-card p-4">
            <label htmlFor={`alloc-${c.id}`} className="font-bold">{c.name}</label>
            <p className="text-sm text-muted-foreground">
              {t('simKinds.alloc.range', { min: c.min, max: c.max })} · {t('simKinds.alloc.priority', { n: c.weight })}
            </p>
            <div className="mt-2 flex items-center gap-3">
              <input id={`alloc-${c.id}`} type="range" min={c.min} max={c.max} step={1} value={values[c.id]}
                aria-label={c.name} onChange={(e) => set(c.id, e.target.value, c.min, c.max)}
                className="w-full" />
              <input type="number" min={c.min} max={c.max} step={1} value={values[c.id]}
                aria-label={c.name} data-testid={`alloc-num-${c.id}`}
                onChange={(e) => set(c.id, e.target.value, c.min, c.max)}
                className="w-20 rounded border bg-background p-1" />
            </div>
          </li>
        ))}
      </ul>
      <button type="button" disabled={busy || left < 0} onClick={() => onSubmit(values)}
        className="mt-4 rounded bg-primary px-4 py-2 text-primary-foreground focus-ring disabled:opacity-50">
        {t('simKinds.alloc.submit')}
      </button>
    </section>
  );
}
