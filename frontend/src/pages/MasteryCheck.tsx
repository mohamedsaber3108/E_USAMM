import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Button } from '@/components/ui/button';
import SEO from '@/components/SEO';
import {
  journeyApi,
  type JourneyAttemptResult,
  type JourneyCardPublic,
  type MasteryCheckCardRef,
  type MasteryCheckRemediation,
  type MasteryCheckResult,
  type MasteryCheckStart,
} from '@/api';
import { getCardRenderer } from '@/components/cards/registry';

type Item = MasteryCheckStart['items'][number];
type Problem = 'notAvailable' | 'notEnoughItems' | 'noScenario' | 'locked' | 'loadFailed' | null;

function httpError(err: unknown): { status?: number; code?: string } {
  const res = (err as { response?: { status?: number; data?: { code?: string } } })?.response;
  return { status: res?.status, code: res?.data?.code };
}

function problemFrom(err: unknown): Problem {
  const { status, code } = httpError(err);
  if (status === 404 || status === 403) return 'notAvailable';
  if (status === 423) return 'locked';
  if (status === 409 && code === 'no_scenario_item') return 'noScenario';
  if (status === 409) return 'notEnoughItems';
  return 'loadFailed';
}

/** One question. It keeps its own choice state and reports the answer upward. */
function CheckItem({ slug, item, index, total, onAnswer }: {
  slug: string; item: Item; index: number; total: number; onAnswer: (id: number, value: unknown) => void;
}) {
  const { t } = useTranslation();
  const [choice, setChoice] = useState<number | null>(null);
  const [text, setText] = useState('');
  const [structured, setStructured] = useState<unknown>(null);
  const Renderer = getCardRenderer(item.type, item.variant, false);
  return (
    <section aria-labelledby={`mc-item-${item.id}`} className="space-y-2 border rounded-lg p-4">
      <div className="flex items-center gap-2 text-xs">
        <span>{t('masteryCheck.itemOf', { n: index + 1, total })}</span>
        {item.is_scenario && <span className="rounded bg-teal-100 text-teal-900 px-2 py-0.5 font-semibold">{t('masteryCheck.scenario')}</span>}
      </div>
      <h2 id={`mc-item-${item.id}`} className="font-semibold">{item.title}</h2>
      <Renderer
        slug={slug}
        title={item.title}
        cardType={item.type}
        detail={item as JourneyCardPublic}
        choice={choice}
        onChoice={(i) => { setChoice(i); onAnswer(item.id, i); }}
        text={text}
        onText={setText}
        answer={structured}
        onAnswer={(v) => { setStructured(v); onAnswer(item.id, v); }}
        disabled={false}
        result={null}
      />
    </section>
  );
}

/** A remediation card: knowledge cards are read here, quiz cards are answered here with the normal attempt call. */
function RemediationCard({ slug, cardRef }: { slug: string; cardRef: MasteryCheckCardRef }) {
  const { t } = useTranslation();
  const [detail, setDetail] = useState<JourneyCardPublic | null>(null);
  const [failed, setFailed] = useState(false);
  const [choice, setChoice] = useState<number | null>(null);
  const [text, setText] = useState('');
  const [structured, setStructured] = useState<unknown>(null);
  const [result, setResult] = useState<JourneyAttemptResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (!open || detail) return;
    journeyApi.card(slug, cardRef.id).then((r) => setDetail(r.data)).catch(() => setFailed(true));
  }, [open, detail, slug, cardRef.id]);

  const send = async () => {
    const answer = structured ?? choice;
    if (answer === null) return;
    setBusy(true);
    try {
      setResult((await journeyApi.attempt(slug, cardRef.id, { answer })).data);
    } catch {
      setFailed(true);
    } finally {
      setBusy(false);
    }
  };

  const Renderer = getCardRenderer(cardRef.type, detail?.variant, false);
  return (
    <li className="border rounded-lg p-3 space-y-2">
      <button type="button" className="font-semibold underline text-teal-700 min-h-11" aria-expanded={open} onClick={() => setOpen(!open)}>
        {t('masteryCheck.openCard')}: {cardRef.title}
      </button>
      {open && failed && <p role="alert" className="text-sm text-red-700">{t('masteryCheck.loadFailed')}</p>}
      {open && detail && cardRef.type !== 'quiz' && <p className="text-sm whitespace-pre-line">{detail.content}</p>}
      {open && detail && cardRef.type === 'quiz' && (
        <div className="space-y-2">
          <Renderer
            slug={slug} title={detail.title} cardType={detail.type} detail={detail}
            choice={choice} onChoice={setChoice} text={text} onText={setText}
            answer={structured} onAnswer={setStructured} disabled={!!result || busy} result={result}
          />
          {result ? (
            <p role="status" className="text-sm"><strong>{result.is_correct ? t('masteryCheck.right') : t('masteryCheck.wrong')}</strong> {result.feedback}</p>
          ) : (
            <Button className="min-h-11" disabled={busy || (choice === null && structured === null)} onClick={() => void send()}>{t('masteryCheck.submit')}</Button>
          )}
        </div>
      )}
    </li>
  );
}

function Remediation({ slug, plan }: { slug: string; plan: MasteryCheckRemediation }) {
  const { t } = useTranslation();
  const groups: { title: string; cards: MasteryCheckCardRef[] }[] = [
    { title: t('masteryCheck.explanation'), cards: plan.explanation ? [plan.explanation] : [] },
    { title: t('masteryCheck.workedExample'), cards: plan.worked_example ? [plan.worked_example] : [] },
    { title: t('masteryCheck.variants'), cards: plan.variants },
  ].filter((g) => g.cards.length > 0);
  return (
    <section aria-labelledby="mc-plan" className="space-y-3">
      <h2 id="mc-plan" className="text-lg font-semibold">{t('masteryCheck.remediationTitle')}</h2>
      <p className="text-sm">{t('masteryCheck.remediationIntro')}</p>
      {groups.map((g) => (
        <div key={g.title} className="space-y-2">
          <h3 className="font-medium">{g.title}</h3>
          <ul className="space-y-2">{g.cards.map((c) => <RemediationCard key={c.id} slug={slug} cardRef={c} />)}</ul>
        </div>
      ))}
    </section>
  );
}

export default function MasteryCheck() {
  const { slug = '', moduleId = '' } = useParams<{ slug: string; moduleId: string }>();
  const { t } = useTranslation();
  const mid = Number(moduleId);
  const [threshold, setThreshold] = useState<number | null>(null);
  const [check, setCheck] = useState<MasteryCheckStart | null>(null);
  const [answers, setAnswers] = useState<Record<string, unknown>>({});
  const [result, setResult] = useState<MasteryCheckResult | null>(null);
  const [problem, setProblem] = useState<Problem>(null);
  const [submitError, setSubmitError] = useState<'badAnswer' | 'submitFailed' | null>(null);
  const [busy, setBusy] = useState(true);

  useEffect(() => {
    let live = true;
    journeyApi.masteryStatus(slug, mid)
      .then((r) => { if (live) { setThreshold(r.data.threshold); setBusy(false); } })
      .catch((e) => { if (live) { setProblem(problemFrom(e)); setBusy(false); } });
    return () => { live = false; };
  }, [slug, mid]);

  const start = async () => {
    setBusy(true);
    setProblem(null);
    setResult(null);
    setAnswers({});
    try {
      const r = await journeyApi.masteryStart(slug, mid);
      setCheck(r.data);
    } catch (e) {
      setProblem(problemFrom(e));
    } finally {
      setBusy(false);
    }
  };

  const submit = async () => {
    if (!check) return;
    setBusy(true);
    setSubmitError(null);
    try {
      const r = await journeyApi.masterySubmit(slug, mid, check.check_id, answers);
      setResult(r.data);
      setCheck(null);
    } catch (e) {
      setSubmitError(httpError(e).status === 400 ? 'badAnswer' : 'submitFailed');
    } finally {
      setBusy(false);
    }
  };

  const pct = (n: number) => Math.round(n * 100);
  const back = <Link className="underline text-teal-700 min-h-11 inline-block" to={`/learn/${slug}`}>{t('masteryCheck.backToLessons')}</Link>;

  if (problem && problem !== 'loadFailed') {
    return (
      <main className="max-w-xl mx-auto p-8 space-y-4">
        <SEO title={t('masteryCheck.title')} />
        <p role="alert">{t(`masteryCheck.${problem === 'locked' ? 'locked' : problem}`)}</p>
        {back}
      </main>
    );
  }

  return (
    <main className="max-w-2xl mx-auto p-6 space-y-4">
      <SEO title={t('masteryCheck.title')} />
      <h1 className="text-xl font-bold">{t('masteryCheck.title')}</h1>
      {problem === 'loadFailed' && (
        <div className="space-y-2">
          <p role="alert">{t('masteryCheck.loadFailed')}</p>
          <Button className="min-h-11" onClick={() => void start()}>{t('masteryCheck.retry')}</Button>
        </div>
      )}
      {!check && !result && !problem && (
        <div className="space-y-3">
          {threshold !== null && <p>{t('masteryCheck.intro', { pct: pct(threshold) })}</p>}
          <Button className="bg-teal-700 hover:bg-teal-800 min-h-11" disabled={busy || threshold === null} onClick={() => void start()}>
            {busy ? t('masteryCheck.starting') : t('masteryCheck.start')}
          </Button>
        </div>
      )}
      {check && (
        <div className="space-y-4">
          <p className="text-sm">{t('masteryCheck.attempt', { n: check.attempt_no })}. {t('masteryCheck.intro', { pct: pct(check.threshold) })}</p>
          {check.items.map((item, i) => (
            <CheckItem
              key={item.id} slug={slug} item={item} index={i} total={check.items.length}
              onAnswer={(id, value) => setAnswers((a) => ({ ...a, [String(id)]: value }))}
            />
          ))}
          {submitError && <p role="alert" className="text-sm text-red-700">{t(`masteryCheck.${submitError}`)}</p>}
          <Button
            className="bg-teal-700 hover:bg-teal-800 min-h-11"
            disabled={busy || Object.keys(answers).length < check.items.length}
            onClick={() => void submit()}
          >
            {busy ? t('masteryCheck.submitting') : t('masteryCheck.submit')}
          </Button>
        </div>
      )}
      {result && (
        <div className="space-y-4">
          <div role="status" className="rounded-lg border p-4 space-y-1">
            <h2 className="text-lg font-semibold">{result.passed ? t('masteryCheck.passedTitle') : t('masteryCheck.failedTitle')}</h2>
            <p>{t('masteryCheck.score', { pct: pct(result.score ?? 0) })}</p>
            <p className="text-sm">{t('masteryCheck.needed', { pct: pct(result.threshold) })}</p>
          </div>
          {!result.passed && result.remediation && <Remediation slug={slug} plan={result.remediation} />}
          <div className="flex flex-wrap gap-3 items-center">
            {!result.passed && (
              <Button className="bg-teal-700 hover:bg-teal-800 min-h-11" disabled={busy} onClick={() => void start()}>{t('masteryCheck.tryAgain')}</Button>
            )}
            {back}
          </div>
        </div>
      )}
    </main>
  );
}
