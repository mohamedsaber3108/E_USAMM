import { useCallback, useEffect, useReducer, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Lock, CheckCircle2, Circle } from 'lucide-react';
import { Button } from '@/components/ui/button';
import SEO from '@/components/SEO';
import { journeyApi, type CardType, type JourneyCardPublic, type JourneyLesson } from '@/api';
import { failureFromStatus, initialLearnState, learnReducer } from './learn/learnReducer';

function httpStatus(err: unknown): number | undefined {
  return (err as { response?: { status?: number } })?.response?.status;
}

function lockedText(t: (k: string) => string, reason: string | null | undefined): string {
  const key = reason ? `learn.lockedReason.${reason}` : '';
  const text = key ? t(key) : '';
  return text && text !== key ? text : t('learn.lockedReason.default');
}

function Sidebar({ lessons, currentLessonId }: { lessons: { module: string; lesson: JourneyLesson }[]; currentLessonId: number | null | undefined }) {
  const { t } = useTranslation();
  return (
    <nav aria-label={t('learn.sidebar')} className="w-full md:w-72 shrink-0 border-b md:border-b-0 md:border-e p-4 space-y-2">
      <h2 className="font-bold text-sm uppercase tracking-wide text-muted-foreground">{t('learn.sidebar')}</h2>
      <ul className="space-y-1">
        {lessons.map(({ module, lesson }) => {
          const locked = lesson.status === 'locked';
          const done = lesson.status === 'completed' || lesson.status === 'mastered';
          const Icon = locked ? Lock : done ? CheckCircle2 : Circle;
          const label = t(`learn.lessonStatus.${lesson.status}`);
          return (
            <li
              key={lesson.id}
              aria-current={lesson.id === currentLessonId ? 'step' : undefined}
              className={`rounded-lg p-2 text-sm ${lesson.id === currentLessonId ? 'bg-teal-50 dark:bg-teal-900/30 font-semibold' : ''} ${locked ? 'opacity-70' : ''}`}
            >
              <div className="text-xs text-muted-foreground">{module}</div>
              <div className="flex items-center gap-2">
                <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                <span>{lesson.title}</span>
                <span className="ms-auto text-xs">{label}</span>
              </div>
              {locked && <p className="text-xs mt-1">{lockedText(t, lesson.locked_reason)}</p>}
            </li>
          );
        })}
      </ul>
    </nav>
  );
}

function CardBody({ card, detail, quizAnswer, setQuizAnswer, text, setText, disabled }: {
  card: { card_type: CardType['card_type']; title: string };
  detail: JourneyCardPublic | null;
  quizAnswer: number | null;
  setQuizAnswer: (v: number) => void;
  text: string;
  setText: (v: string) => void;
  disabled: boolean;
}) {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const arDetails = detail?.details_ar;
  const body = isAr && detail?.content_ar ? detail.content_ar : detail?.content;
  const details = ((isAr && arDetails && Object.keys(arDetails).length ? arDetails : detail?.details) ?? {}) as Record<string, unknown>;
  const options = Array.isArray(details.options) ? (details.options as string[]) : [];
  const extras = ['explanation', 'example', 'whyItMatters', 'discussionGoal', 'followUp', 'usageRule', 'learningEffect', 'expectedOutput']
    .filter(k => card.card_type !== 'quiz' && typeof details[k] === 'string' && details[k]);
  return (
    <div className="space-y-4">
      {body && <p className="leading-relaxed">{body}</p>}
      {extras.map(k => (
        <p key={k} className="text-sm leading-relaxed whitespace-pre-line">{String(details[k])}</p>
      ))}
      {card.card_type === 'quiz' && options.length > 0 && (
        <div role="radiogroup" aria-label={card.title} className="space-y-2">
          {options.map((opt, i) => (
            <button
              key={i}
              type="button"
              role="radio"
              aria-checked={quizAnswer === i}
              disabled={disabled}
              onClick={() => setQuizAnswer(i)}
              className={`block w-full text-start border rounded-lg p-3 text-sm min-h-11 ${quizAnswer === i ? 'border-teal-600 bg-teal-50 dark:bg-teal-900/30' : ''}`}
            >
              {opt}
            </button>
          ))}
        </div>
      )}
      {card.card_type === 'action' && (
        <textarea
          className="w-full border rounded-lg p-3 text-sm min-h-[100px]"
          aria-label={t('learn.answerPlaceholder')}
          placeholder={t('learn.answerPlaceholder')}
          value={text}
          disabled={disabled}
          onChange={e => setText(e.target.value)}
        />
      )}
    </div>
  );
}

export default function LearnPlayer() {
  const { slug = '' } = useParams<{ slug: string }>();
  const { t } = useTranslation();
  const [state, dispatch] = useReducer(learnReducer, initialLearnState);
  const [quizAnswer, setQuizAnswer] = useState<number | null>(null);
  const [text, setText] = useState('');

  const load = useCallback(async () => {
    dispatch({ type: 'load' });
    setQuizAnswer(null);
    setText('');
    try {
      const [outline, next] = await Promise.all([journeyApi.outline(slug), journeyApi.next(slug)]);
      const card = next.data.card;
      let detail: JourneyCardPublic | null = null;
      if (card) {
        try {
          detail = (await journeyApi.card(slug, card.id)).data;
        } catch {
          // 404, 423 or network: show the error state with retry, never a blank quiz
          dispatch({ type: 'failed', failure: 'error' });
          return;
        }
      }
      dispatch({ type: 'loaded', outline: outline.data, card, detail });
    } catch (err) {
      dispatch({ type: 'failed', failure: failureFromStatus(httpStatus(err)) });
    }
  }, [slug]);

  useEffect(() => {
    void load();
  }, [load]);

  const submit = async () => {
    const card = state.card;
    if (!card) return;
    const answer = card.card_type === 'quiz' ? quizAnswer : card.card_type === 'action' ? text.trim() : 'completed';
    dispatch({ type: 'submit' });
    try {
      const res = await journeyApi.attempt(slug, card.id, { answer });
      dispatch({ type: 'submitted', result: res.data });
    } catch (err) {
      const status = httpStatus(err);
      if (status === 423) {
        const reason = (err as { response?: { data?: { reason?: string | null } } }).response?.data?.reason ?? null;
        dispatch({ type: 'locked', reason });
      } else if (status === 400) {
        dispatch({ type: 'submitError', error: 'badAnswer' });
      } else if (status === 404 || status === 403) {
        dispatch({ type: 'failed', failure: failureFromStatus(status) });
      } else {
        dispatch({ type: 'submitError', error: 'failed' });
      }
    }
  };

  if (state.phase === 'loading') {
    return <div className="p-8" role="status">{t('learn.loading')}</div>;
  }

  if (state.phase === 'failed') {
    return (
      <main className="max-w-xl mx-auto p-8 space-y-4">
        <SEO title={t('learn.sidebar')} />
        {state.failure === 'notAvailable' && (
          <>
            <p role="alert">{t('learn.notAvailable')}</p>
            <Link className="underline text-teal-700 min-h-11 inline-block" to={`/player/${slug}`}>{t('learn.openClassic')}</Link>
          </>
        )}
        {state.failure === 'notEnrolled' && (
          <>
            <p role="alert">{t('learn.notEnrolled')}</p>
            <Link className="underline text-teal-700 min-h-11 inline-block" to={`/courses/${slug}`}>{t('learn.goToCourse')}</Link>
          </>
        )}
        {state.failure === 'error' && (
          <>
            <p role="alert">{t('learn.failed')}</p>
            <Button onClick={() => void load()}>{t('learn.retry')}</Button>
          </>
        )}
      </main>
    );
  }

  const lessons = (state.outline?.modules ?? []).flatMap(m => m.lessons.map(lesson => ({ module: m.title, lesson })));
  const card = state.card;
  const needsAnswer = card?.card_type === 'quiz' ? quizAnswer === null : card?.card_type === 'action' ? !text.trim() : false;
  const result = state.result;
  const locked = state.lockedReason !== undefined;

  return (
    <div className="min-h-screen flex flex-col md:flex-row">
      <SEO title={state.outline?.course.title ?? t('learn.sidebar')} />
      <Sidebar lessons={lessons} currentLessonId={card?.lesson_id} />
      <main className="flex-1 p-6 max-w-2xl space-y-4">
        <h1 className="text-xl font-bold">{state.outline?.course.title}</h1>
        {!card && <p>{t('learn.allDone')}</p>}
        {card && (
          <section aria-labelledby="learn-card-title" className="space-y-4">
            <span className="text-xs uppercase font-bold tracking-wider">{t(`learn.cardType.${card.card_type}`)}</span>
            <h2 id="learn-card-title" className="text-lg font-semibold">{card.title}</h2>
            <CardBody
              card={card}
              detail={state.detail}
              quizAnswer={quizAnswer}
              setQuizAnswer={setQuizAnswer}
              text={text}
              setText={setText}
              disabled={!!result || state.submitting}
            />
            {locked && (
              <div role="alert" className="border border-amber-300 bg-amber-50 text-amber-900 rounded-lg p-3 text-sm">
                <strong>{t('learn.lockedTitle')}</strong>
                <p>{lockedText(t, state.lockedReason)}</p>
              </div>
            )}
            {state.submitError && <p role="alert" className="text-sm text-red-700">{t(`learn.${state.submitError === 'badAnswer' ? 'badAnswer' : 'submitFailed'}`)}</p>}
            {result && (
              <div role="status" className="rounded-lg border p-3 text-sm">
                {result.is_correct !== null && <strong>{result.is_correct ? t('learn.correct') : t('learn.incorrect')}</strong>}
                {result.feedback && <p>{result.feedback}</p>}
              </div>
            )}
            {result ? (
              <Button className="bg-teal-700 hover:bg-teal-800 min-h-11" onClick={() => void load()}>{t('learn.continue')}</Button>
            ) : (
              <Button className="bg-teal-700 hover:bg-teal-800 min-h-11" disabled={state.submitting || needsAnswer} onClick={() => void submit()}>
                {state.submitting ? t('learn.submitting') : card.card_type === 'knowledge' ? t('learn.gotIt') : t('learn.submit')}
              </Button>
            )}
          </section>
        )}
      </main>
    </div>
  );
}
