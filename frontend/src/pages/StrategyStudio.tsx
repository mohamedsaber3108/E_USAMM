import { useMemo, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import SEO from '@/components/SEO';
import { Skeleton } from '@/components/LoadingSpinner';
import { httpStatus } from '@/hooks/useProgramsEnabled';
import {
  strategyStudioApi,
  type Answers,
  type Bilingual,
  type ItemRow,
  type Rated,
  type StudioAttempt,
  type StudioDef,
  type StudioField,
} from '@/api/strategyStudio';

// P28-14 Strategy Studio: SWOT to TOWS, Jobs to be done, Five forces, Board memo.
// The server owns the studio definitions, the evidence check and the AI rubric. This page only collects answers.

const pick = (b: Bilingual, isAr: boolean) => (isAr ? b.ar || b.en : b.en || b.ar);

function emptyAnswers(def: StudioDef): Answers {
  const out: Answers = {};
  for (const f of def.fields) {
    if (f.type === 'text') out[f.key] = '';
    else if (f.type === 'items') out[f.key] = Array.from({ length: Math.max(f.min_items, 1) }, () => ({ point: '', evidence: '' }));
    else out[f.key] = { rating: null, evidence: '' };
  }
  return out;
}

function useStudios() {
  return useQuery({
    queryKey: ['strategy-studio', 'list'],
    queryFn: async () => (await strategyStudioApi.list()).data.results,
    retry: (count, err) => httpStatus(err) !== 404 && count < 2,
    staleTime: 10 * 60 * 1000,
  });
}

function Unavailable({ isAr }: { isAr: boolean }) {
  const { t } = useTranslation();
  return (
    <div className="min-h-[60vh] flex items-center justify-center px-4" dir={isAr ? 'rtl' : 'ltr'}>
      <div className="text-center max-w-md" role="status">
        <h1 className="text-xl font-semibold">{t('strategyStudio.unavailableTitle')}</h1>
        <p className="text-sm text-muted-foreground mt-2">{t('strategyStudio.unavailableBody')}</p>
      </div>
    </div>
  );
}

function FieldInput({
  field, value, onChange, isAr, evidenceLabel,
}: {
  field: StudioField; value: Answers[string]; onChange: (v: Answers[string]) => void; isAr: boolean; evidenceLabel: string;
}) {
  const { t } = useTranslation();
  const id = `studio-${field.key}`;
  const label = pick(field.label, isAr);
  const help = pick(field.help, isAr);

  if (field.type === 'text') {
    return (
      <div className="space-y-1">
        <label htmlFor={id} className="font-medium block">{label}</label>
        {help && <p className="text-xs text-muted-foreground">{help}</p>}
        <textarea id={id} className="w-full rounded-md border bg-background p-2 min-h-[88px]" value={value as string}
          onChange={(e) => onChange(e.target.value)} />
      </div>
    );
  }

  if (field.type === 'rated') {
    const v = value as Rated;
    return (
      <fieldset className="space-y-2">
        <legend className="font-medium">{label}</legend>
        {help && <p className="text-xs text-muted-foreground">{help}</p>}
        <div className="flex gap-2" role="radiogroup" aria-label={t('strategyStudio.rating')}>
          {[1, 2, 3, 4, 5].map((n) => (
            <button key={n} type="button" role="radio" aria-checked={v.rating === n}
              className={`h-10 w-10 rounded-md border ${v.rating === n ? 'bg-primary text-primary-foreground' : 'bg-background'}`}
              onClick={() => onChange({ ...v, rating: n })}>{n}</button>
          ))}
        </div>
        <label className="sr-only" htmlFor={`${id}-ev`}>{evidenceLabel}</label>
        <input id={`${id}-ev`} className="w-full rounded-md border bg-background p-2" placeholder={evidenceLabel}
          value={v.evidence} onChange={(e) => onChange({ ...v, evidence: e.target.value })} />
      </fieldset>
    );
  }

  const rows = value as ItemRow[];
  const setRow = (i: number, patch: Partial<ItemRow>) => onChange(rows.map((r, j) => (j === i ? { ...r, ...patch } : r)));
  return (
    <fieldset className="space-y-2">
      <legend className="font-medium">{label}</legend>
      {help && <p className="text-xs text-muted-foreground">{help}</p>}
      {rows.map((r, i) => (
        <div key={i} className="grid gap-2 md:grid-cols-[1fr_1fr_auto] items-start">
          <input aria-label={`${label} ${i + 1}: ${t('strategyStudio.point')}`} className="rounded-md border bg-background p-2"
            placeholder={t('strategyStudio.point')} value={r.point} onChange={(e) => setRow(i, { point: e.target.value })} />
          <input aria-label={`${label} ${i + 1}: ${evidenceLabel}`} className="rounded-md border bg-background p-2"
            placeholder={evidenceLabel} value={r.evidence} onChange={(e) => setRow(i, { evidence: e.target.value })} />
          <button type="button" className="text-sm text-muted-foreground underline disabled:opacity-40"
            disabled={rows.length <= 1} onClick={() => onChange(rows.filter((_, j) => j !== i))}>
            {t('strategyStudio.removeRow')}
          </button>
        </div>
      ))}
      {rows.length < 12 && (
        <button type="button" className="text-sm underline" onClick={() => onChange([...rows, { point: '', evidence: '' }])}>
          {t('strategyStudio.addRow')}
        </button>
      )}
    </fieldset>
  );
}

function Result({ attempt, def, isAr }: { attempt: StudioAttempt; def: StudioDef; isAr: boolean }) {
  const { t } = useTranslation();
  const fb = attempt.feedback;
  const labelOf = (id: string) => {
    const c = def.rubric.find((r) => r.id === id);
    return c ? pick(c.label, isAr) : id;
  };
  return (
    <section aria-live="polite" className="rounded-xl border bg-card p-4 space-y-3">
      <p className="font-semibold">{t(`strategyStudio.status.${attempt.status}`)}</p>
      {attempt.status === 'needs_work' && (
        <>
          <p className="text-sm">{t('strategyStudio.needsWork')}</p>
          <ul className="list-disc ps-5 text-sm space-y-1">
            {attempt.precheck.map((p, i) => <li key={i}>{isAr ? p.ar : p.en}</li>)}
          </ul>
        </>
      )}
      {attempt.status === 'ai_unavailable' && fb.message && <p className="text-sm">{pick(fb.message, isAr)}</p>}
      {attempt.status === 'evaluated' && (
        <>
          <p className="text-2xl font-bold">{t('strategyStudio.score')}: {attempt.score} / 100</p>
          <h3 className="font-semibold">{t('strategyStudio.rubric')}</h3>
          <ul className="space-y-1 text-sm">
            {(fb.criteria ?? []).map((c) => (
              <li key={c.id}><span className="font-medium">{labelOf(c.id)}: {c.score}/5.</span> {c.comment}</li>
            ))}
          </ul>
          {!!fb.generic_points?.length && (
            <>
              <h3 className="font-semibold">{t('strategyStudio.genericPoints')}</h3>
              <ul className="list-disc ps-5 text-sm">{fb.generic_points.map((g, i) => <li key={i}>{g}</li>)}</ul>
            </>
          )}
          {!!fb.strengths?.length && (
            <>
              <h3 className="font-semibold">{t('strategyStudio.strengths')}</h3>
              <ul className="list-disc ps-5 text-sm">{fb.strengths.map((g, i) => <li key={i}>{g}</li>)}</ul>
            </>
          )}
          {!!fb.improvements?.length && (
            <>
              <h3 className="font-semibold">{t('strategyStudio.improvements')}</h3>
              <ul className="list-disc ps-5 text-sm">{fb.improvements.map((g, i) => <li key={i}>{g}</li>)}</ul>
            </>
          )}
          {fb.next_step && <p className="text-sm"><span className="font-semibold">{t('strategyStudio.nextStep')}:</span> {fb.next_step}</p>}
        </>
      )}
    </section>
  );
}

function StudioForm({ def, isAr }: { def: StudioDef; isAr: boolean }) {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [answers, setAnswers] = useState<Answers>(() => emptyAnswers(def));
  const evidenceLabel = pick(def.evidence_label, isAr);
  const history = useQuery({
    queryKey: ['strategy-studio', 'attempts', def.kind],
    queryFn: async () => (await strategyStudioApi.attempts(def.kind)).data.results,
  });
  const run = useMutation({
    mutationFn: async () => (await strategyStudioApi.evaluate(def.kind, answers, isAr ? 'ar' : 'en')).data,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['strategy-studio', 'attempts', def.kind] }),
  });

  return (
    <div className="grid gap-8 lg:grid-cols-[2fr_1fr]">
      <form className="space-y-6" onSubmit={(e) => { e.preventDefault(); run.mutate(); }}>
        {def.fields.map((f) => (
          <FieldInput key={f.key} field={f} isAr={isAr} evidenceLabel={evidenceLabel} value={answers[f.key]}
            onChange={(v) => setAnswers((a) => ({ ...a, [f.key]: v }))} />
        ))}
        <button type="submit" disabled={run.isPending}
          className="rounded-md bg-primary text-primary-foreground px-4 py-2 font-medium disabled:opacity-60">
          {run.isPending ? t('strategyStudio.checking') : t('strategyStudio.submit')}
        </button>
        {run.isError && <p role="alert" className="text-sm text-destructive">{t('strategyStudio.error')}</p>}
        {run.data && <Result attempt={run.data} def={def} isAr={isAr} />}
      </form>
      <aside className="space-y-2">
        <h2 className="font-semibold">{t('strategyStudio.history')}</h2>
        {(history.data ?? []).length === 0 && <p className="text-sm text-muted-foreground">{t('strategyStudio.noHistory')}</p>}
        <ul className="space-y-2">
          {(history.data ?? []).map((a) => (
            <li key={a.id} className="rounded-md border p-2 text-sm">
              <span className="font-medium">{t(`strategyStudio.status.${a.status}`)}</span>
              {a.score !== null && <span> · {a.score}/100</span>}
              <span className="block text-xs text-muted-foreground">{new Date(a.created_at).toLocaleString(isAr ? 'ar-EG' : 'en-GB')}</span>
            </li>
          ))}
        </ul>
      </aside>
    </div>
  );
}

export default function StrategyStudio() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const { kind } = useParams<{ kind?: string }>();
  const { data = [], isLoading, error } = useStudios();
  const current = useMemo(() => data.find((s) => s.kind === kind), [data, kind]);

  if (httpStatus(error) === 404) return <Unavailable isAr={isAr} />;

  return (
    <div className="container mx-auto px-4 py-10 max-w-6xl" dir={isAr ? 'rtl' : 'ltr'}>
      <SEO title={current ? pick(current.title, isAr) : t('strategyStudio.title')} description={t('strategyStudio.subtitle')}
        url={kind ? `/strategy-studio/${kind}` : '/strategy-studio'} />
      {current ? (
        <>
          <Link to="/strategy-studio" className="text-sm underline">{t('strategyStudio.back')}</Link>
          <h1 className="text-3xl font-bold mt-2">{pick(current.title, isAr)}</h1>
          <p className="text-muted-foreground mt-2 mb-8">{pick(current.summary, isAr)}</p>
          <StudioForm key={current.kind} def={current} isAr={isAr} />
        </>
      ) : (
        <>
          <h1 className="text-3xl font-bold">{t('strategyStudio.title')}</h1>
          <p className="text-muted-foreground mt-2 mb-8">{t('strategyStudio.subtitle')}</p>
          {isLoading ? (
            <div className="grid gap-4 md:grid-cols-2">
              {Array.from({ length: 4 }).map((_, i) => <Skeleton key={i} className="h-36 w-full rounded-xl" />)}
            </div>
          ) : (
            <ul className="grid gap-4 md:grid-cols-2">
              {data.map((s) => (
                <li key={s.kind} className="rounded-xl border bg-card p-5 flex flex-col gap-3">
                  <h2 className="text-xl font-semibold">{pick(s.title, isAr)}</h2>
                  <p className="text-sm text-muted-foreground flex-1">{pick(s.summary, isAr)}</p>
                  <Link to={`/strategy-studio/${s.kind}`} className="self-start rounded-md bg-primary text-primary-foreground px-4 py-2 text-sm font-medium">
                    {t('strategyStudio.open')}
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </>
      )}
    </div>
  );
}
