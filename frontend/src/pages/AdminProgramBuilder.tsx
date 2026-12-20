import { useState } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { adminApi, type BuilderBrief, type BuilderJob, type BuilderOutline } from '@/api/admin';
import { useAuth } from '@/contexts/AuthContext';

// Program builder wizard (B2). Staff only. Uses the B1a/B1b/B1c staff API as it is.
// The API answers 404 while PROGRAM_BUILDER_ENABLED is off, so the page then shows "off" and the menu hides the link.
// Everything the AI writes is a draft. No step writes a price: the band is shown, never applied.

const STEP_COUNT = 5;
const EMPTY_BRIEF: BuilderBrief = {
  title: '', audience: '', goal: '', level: 'beginner', language: 'en', session_count: 8,
};

type ApiError = { response?: { status?: number; data?: { detail?: string; detail_ar?: string } } };

export default function AdminProgramBuilder() {
  const { t, i18n } = useTranslation();
  const { user } = useAuth();
  const isAr = i18n.language === 'ar';
  const dir = ['ltr', 'rtl'][Number(isAr)];
  const [params, setParams] = useSearchParams();
  const [step, setStep] = useState(0);
  const [brief, setBrief] = useState<BuilderBrief>(EMPTY_BRIEF);
  const [job, setJob] = useState<BuilderJob | null>(null);
  const [outline, setOutline] = useState<BuilderOutline | null>(null);
  const [kept, setKept] = useState(false);
  const [queued, setQueued] = useState<number | null>(null);
  const [message, setMessage] = useState('');
  const [titleError, setTitleError] = useState(false);

  const probe = useQuery({
    queryKey: ['b2-probe'],
    queryFn: async () => (await adminApi.builderProbe()).data,
    retry: false,
    enabled: Boolean(user?.is_staff),
  });
  const status = (probe.error as ApiError | null)?.response?.status;
  const ready = probe.isSuccess;

  // Resume from ?job=<id> (the id is in the address after the brief is saved).
  const jobParam = Number(params.get('job'));
  useQuery({
    queryKey: ['b2-resume', jobParam],
    enabled: ready && Number.isInteger(jobParam) && jobParam > 0 && job === null,
    retry: false,
    queryFn: async () => {
      const j = (await adminApi.programBuilder.getJob(jobParam)).data;
      setJob(j);
      const last = j.outlines?.[j.outlines.length - 1] ?? null;
      setOutline(last);
      setStep(last ? 1 : 0);
      return j;
    },
  });

  const fail = (e: unknown) => {
    const d = (e as ApiError)?.response?.data;
    const text = (isAr && d?.detail_ar) || d?.detail;
    setMessage(text || t('b2.error'));
  };

  const saveBrief = useMutation({
    mutationFn: async () => (await adminApi.programBuilder.createJob(brief)).data,
    onSuccess: (j) => {
      setJob(j);
      setParams({ job: String(j.id) });
      setMessage(t('b2.brief.saved', { id: j.id }));
    },
    onError: fail,
  });
  const makeOutline = useMutation({
    mutationFn: async () => (await adminApi.programBuilder.makeOutline(job!.id)).data,
    onSuccess: (o) => {
      setOutline(o);
      setKept(false);
      setMessage('');
    },
    onError: fail,
  });
  const start = useMutation({
    mutationFn: async () => (await adminApi.programBuilder.startSessions(outline!.id)).data,
    onSuccess: (r) => {
      setQueued(r.queued);
      setMessage('');
      void sessions.refetch();
    },
    onError: fail,
  });
  const sessions = useQuery({
    queryKey: ['b2-sessions', outline?.id],
    enabled: ready && step === 2 && Boolean(outline),
    retry: false,
    queryFn: async () => (await adminApi.programBuilder.listSessions(outline!.id)).data.results,
  });
  const bands = useQuery({
    queryKey: ['b2-bands', job?.id],
    enabled: ready && step === 3 && Boolean(job),
    retry: false,
    queryFn: async () => (await adminApi.programBuilder.listBands(job!.id)).data,
  });
  const suggest = useMutation({
    mutationFn: async () => (await adminApi.programBuilder.suggestBand(job!.id)).data,
    onSuccess: () => {
      setMessage('');
      void bands.refetch();
    },
    onError: fail,
  });
  const costs = useQuery({
    queryKey: ['b2-costs', job?.id],
    enabled: ready && step === 4 && Boolean(job),
    retry: false,
    queryFn: async () => (await adminApi.programBuilder.costs(job!.id)).data,
  });

  const stepLabels = [t('b2.steps.brief'), t('b2.steps.outline'), t('b2.steps.sessions'), t('b2.steps.price'), t('b2.steps.cost')];
  const sessionRows = sessions.data ?? [];
  const canNext = [job !== null, kept, sessionRows.length > 0 || (queued ?? 0) > 0, true][step] ?? false;

  const go = (n: number) => {
    setMessage('');
    setStep(n);
  };
  const submitBrief = () => {
    if (!brief.title.trim()) {
      setTitleError(true);
      return;
    }
    setTitleError(false);
    saveBrief.mutate();
  };
  const set = <K extends keyof BuilderBrief>(k: K, v: BuilderBrief[K]) => setBrief((b) => ({ ...b, [k]: v }));
  const fieldClass = 'rounded border px-3 py-2 w-full';

  let body;
  if (!user?.is_staff) {
    body = null;
  } else if (probe.isLoading) {
    body = <p>{t('b2.loading')}</p>;
  } else if (status === 404) {
    body = <p data-testid="b2-off">{t('b2.off')}</p>;
  } else if (status === 403 || status === 401) {
    body = <p data-testid="b2-forbidden">{t('b2.forbidden')}</p>;
  } else if (probe.isError) {
    body = <p role="alert">{t('b2.error')}</p>;
  } else {
    body = (
      <>
        <ol className="flex flex-wrap gap-2 mb-2" aria-label={t('b2.stepsLabel')}>
          {stepLabels.map((label, i) => (
            <li key={i} aria-current={i === step ? 'step' : undefined} className={i === step ? 'font-bold underline' : ''}>
              {i + 1}. {label}
            </li>
          ))}
        </ol>
        <p className="text-sm mb-4" data-testid="b2-step-of">{t('b2.stepOf', { n: step + 1, total: STEP_COUNT })}</p>
        {message && <p role="alert" data-testid="b2-message" className="mb-3">{message}</p>}

        {step === 0 && (
          <section data-testid="b2-step-brief" className="space-y-3 max-w-xl">
            <label className="block">
              {t('b2.brief.title')}
              <input className={fieldClass} value={brief.title} maxLength={200} disabled={job !== null}
                onChange={(e) => set('title', e.target.value)} />
            </label>
            {titleError && <p role="alert">{t('b2.brief.needTitle')}</p>}
            <label className="block">
              {t('b2.brief.audience')}
              <textarea className={fieldClass} value={brief.audience} maxLength={2000} disabled={job !== null}
                onChange={(e) => set('audience', e.target.value)} />
            </label>
            <label className="block">
              {t('b2.brief.goal')}
              <textarea className={fieldClass} value={brief.goal} maxLength={2000} disabled={job !== null}
                onChange={(e) => set('goal', e.target.value)} />
            </label>
            <label className="block">
              {t('b2.brief.level')}
              <select className={fieldClass} value={brief.level} disabled={job !== null}
                onChange={(e) => set('level', e.target.value as BuilderBrief['level'])}>
                <option value="beginner">{t('b2.brief.levels.beginner')}</option>
                <option value="intermediate">{t('b2.brief.levels.intermediate')}</option>
                <option value="advanced">{t('b2.brief.levels.advanced')}</option>
              </select>
            </label>
            <label className="block">
              {t('b2.brief.language')}
              <select className={fieldClass} value={brief.language} disabled={job !== null}
                onChange={(e) => set('language', e.target.value as BuilderBrief['language'])}>
                <option value="en">{t('b2.brief.languages.en')}</option>
                <option value="ar">{t('b2.brief.languages.ar')}</option>
              </select>
            </label>
            <label className="block">
              {t('b2.brief.sessionCount')}
              <input className={fieldClass} type="number" min={1} max={40} value={brief.session_count} disabled={job !== null}
                onChange={(e) => set('session_count', Number(e.target.value))} />
            </label>
            <button type="button" className="rounded border px-4 py-2" disabled={job !== null || saveBrief.isPending}
              onClick={submitBrief}>
              {t('b2.brief.save')}
            </button>
          </section>
        )}

        {step === 1 && (
          <section data-testid="b2-step-outline" className="space-y-3">
            <button type="button" className="rounded border px-4 py-2" disabled={makeOutline.isPending}
              onClick={() => makeOutline.mutate()}>
              {outline ? t('b2.outline.again') : t('b2.outline.make')}
            </button>
            {outline ? (
              <div>
                <p className="font-semibold" data-testid="b2-outline-draft">{t('b2.outline.draft')}</p>
                <ol className="list-decimal ps-6 space-y-2 my-3">
                  {outline.sessions.map((s) => (
                    <li key={s.order}>
                      <span className="font-medium">{isAr && s.title_ar ? s.title_ar : s.title_en}</span>
                      {s.objectives.length > 0 && (
                        <ul className="list-disc ps-6 text-sm">
                          {s.objectives.map((o, i) => <li key={i}>{o}</li>)}
                        </ul>
                      )}
                    </li>
                  ))}
                </ol>
                <button type="button" className="rounded border px-4 py-2" disabled={kept} onClick={() => setKept(true)}>
                  {t('b2.outline.keep')}
                </button>
                {kept && <p data-testid="b2-outline-kept">{t('b2.outline.kept')}</p>}
              </div>
            ) : (
              <p>{t('b2.outline.empty')}</p>
            )}
          </section>
        )}

        {step === 2 && (
          <section data-testid="b2-step-sessions" className="space-y-3">
            <p className="text-sm">{t('b2.sessions.note')}</p>
            <div className="flex gap-2">
              <button type="button" className="rounded border px-4 py-2" disabled={start.isPending || queued !== null}
                onClick={() => start.mutate()}>
                {t('b2.sessions.start')}
              </button>
              <button type="button" className="rounded border px-4 py-2" onClick={() => void sessions.refetch()}>
                {t('b2.sessions.refresh')}
              </button>
            </div>
            {queued !== null && <p>{t('b2.sessions.queued', { count: queued })}</p>}
            {sessionRows.length === 0 ? (
              <p>{t('b2.sessions.empty')}</p>
            ) : (
              <ul className="space-y-1" data-testid="b2-session-list">
                {sessionRows.map((s) => (
                  <li key={s.id}>
                    {t('b2.outline.session', { n: s.session_order + 1 })}: {t('b2.sessions.status')} {s.status}
                    {s.status === 'needs_fix' && <span> {t('b2.sessions.fixNeeded')}</span>}
                  </li>
                ))}
              </ul>
            )}
          </section>
        )}

        {step === 3 && (
          <section data-testid="b2-step-price" className="space-y-3">
            <p className="text-sm" data-testid="b2-price-note">{t('b2.price.note')}</p>
            <button type="button" className="rounded border px-4 py-2" disabled={suggest.isPending}
              onClick={() => suggest.mutate()}>
              {t('b2.price.ask')}
            </button>
            {(bands.data?.results ?? []).length === 0 ? (
              <p>{t('b2.price.none')}</p>
            ) : (
              <ul className="space-y-2" data-testid="b2-band-list">
                {(bands.data?.results ?? []).map((b) => (
                  <li key={b.id}>
                    <p className="font-semibold">{t('b2.price.range', { low: b.low, high: b.high, currency: b.currency })}</p>
                    <p className="text-sm">{b.rationale}</p>
                    <p className="text-sm">{t('b2.price.notApplied')}</p>
                  </li>
                ))}
              </ul>
            )}
          </section>
        )}

        {step === 4 && (
          <section data-testid="b2-step-cost" className="space-y-3">
            <button type="button" className="rounded border px-4 py-2" onClick={() => void costs.refetch()}>
              {t('b2.cost.refresh')}
            </button>
            {costs.data && (
              <div>
                <p>{t('b2.cost.tokensIn')}: {costs.data.tokens_in}</p>
                <p>{t('b2.cost.tokensOut')}: {costs.data.tokens_out}</p>
                <p data-testid="b2-cost-total">
                  {t('b2.cost.total')}: {costs.data.usd ?? t('b2.cost.unknown')}
                </p>
                {costs.data.usd === null && (
                  <p className="text-sm">
                    {t('b2.cost.knownPart', { usd: costs.data.usd_known_part })} {(isAr && costs.data.usd_reason_ar) || costs.data.usd_reason}
                  </p>
                )}
                {costs.data.rows.length === 0 ? (
                  <p>{t('b2.cost.empty')}</p>
                ) : (
                  <ul>
                    {costs.data.rows.map((r) => (
                      <li key={r.id}>{t('b2.cost.step')} {r.step}: {r.tokens_in} / {r.tokens_out} / {r.usd ?? t('b2.cost.unknown')}</li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </section>
        )}

        <div className="flex gap-2 mt-6">
          <button type="button" className="rounded border px-4 py-2" disabled={step === 0} onClick={() => go(step - 1)}>
            {t('b2.back')}
          </button>
          <button type="button" className="rounded border px-4 py-2" disabled={step === STEP_COUNT - 1 || !canNext}
            onClick={() => go(step + 1)}>
            {t('b2.next')}
          </button>
        </div>
      </>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8" dir={dir} data-testid="b2-root">
      <SEO title={t('b2.title')} description={t('b2.title')} url="/admin/programs/builder" />
      <h1 className="text-2xl font-bold">{t('b2.title')}</h1>
      <p className="text-sm text-muted-foreground mb-4">{t('b2.subtitle')}</p>
      {body}
    </div>
  );
}
