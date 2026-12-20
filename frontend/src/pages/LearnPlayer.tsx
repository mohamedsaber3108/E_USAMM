import { useCallback, useEffect, useReducer, useRef, useState } from 'react';
import { Link, Navigate, useParams, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ChevronLeft, ChevronRight } from 'lucide-react';
import { Button } from '@/components/ui/button';
import SEO from '@/components/SEO';
import SourcesPanel from '@/components/SourcesPanel';
import { journeyApi, type JourneyCardPublic, type JourneyNextCard } from '@/api';
import { getCardRenderer } from '@/components/cards/registry';
import ConfidenceTaps from '@/components/learn/ConfidenceTaps';
import FeedbackPanel from '@/components/learn/FeedbackPanel';
import HintLadder from '@/components/learn/HintLadder';
import { hintsEnabled, hintsAffectCredit, servedHints } from '@/api/p27/hints';
import ExploreMap, { lockedText } from '@/features/journey/ExploreMap';
import ReturnToPath from '@/features/journey/ReturnToPath';
import { LessonEnd, LessonStart } from '@/features/journey/LessonFlow';
import ReviewGrid from '@/features/journey/ReviewGrid';
import MapSheet from '@/features/journey/MapSheet';
import { buildExploreTree, flatCards, isOffPath, neighbours } from '@/features/journey/exploreTree';
import CourseAccessLocked from '@/components/CourseAccessLocked';
import { courseAccessLocked, type CourseAccessLockedBody } from '@/lib/courseAccess';
import { failureFromStatus, initialLearnState, learnReducer } from './learn/learnReducer';

function httpStatus(err: unknown): number | undefined {
  return (err as { response?: { status?: number } })?.response?.status;
}

export default function LearnPlayer() {
  const { slug = '' } = useParams<{ slug: string }>();
  const [params, setParams] = useSearchParams();
  const cardParam = Number(params.get('card')) || null; // ?card=<id> also opens the P02 review link
  const { t } = useTranslation();
  const [state, dispatch] = useReducer(learnReducer, initialLearnState);
  const headingRef = useRef<HTMLHeadingElement>(null);
  const [quizAnswer, setQuizAnswer] = useState<number | null>(null);
  const [text, setText] = useState('');
  const [structured, setStructured] = useState<unknown>(null);
  const [review, setReview] = useState(false); // P01-S2-T02: flip-grid of completed lessons
  const [confidence, setConfidence] = useState<number | null>(null);
  const [hintCount, setHintCount] = useState(0); // P27-04b: steps opened on this card (display only)
  const [accessLock, setAccessLock] = useState<CourseAccessLockedBody | null>(null); // RQ-104 403 screen

  const load = useCallback(async () => {
    dispatch({ type: 'load' });
    setAccessLock(null);
    setQuizAnswer(null);
    setText('');
    setStructured(null);
    setConfidence(null);
    setHintCount(0);
    try {
      const [outline, next] = await Promise.all([journeyApi.outline(slug), journeyApi.next(slug)]);
      // An explicit ?card=<id> that is in the outline wins; anything else follows the guided next card.
      const picked = cardParam
        ? buildExploreTree(outline.data, null).flatMap(m => m.lessons.flatMap(l => l.cards)).find(c => c.id === cardParam)
        : undefined;
      const card: JourneyNextCard | null = picked
        ? { id: picked.id, card_id: '', title: picked.title, card_type: picked.cardType, phase: null, lesson_id: picked.lessonId }
        : next.data.card;
      let detail: JourneyCardPublic | null = null;
      if (card) {
        try {
          detail = (await journeyApi.card(slug, card.id)).data;
        } catch (err) {
          if (picked && httpStatus(err) === 423) {
            // a picked card can be locked: say why, keep the map and the way back
            const reason = (err as { response?: { data?: { reason?: string | null } } }).response?.data?.reason ?? null;
            dispatch({ type: 'loaded', outline: outline.data, card, detail: null, lockedReason: reason });
            return;
          }
          const lock = courseAccessLocked(err);
          if (lock) {
            setAccessLock(lock);
            return;
          }
          // 404 or network: show the error state with retry, never a blank quiz
          dispatch({ type: 'failed', failure: 'error' });
          return;
        }
      }
      dispatch({ type: 'loaded', outline: outline.data, card, detail });
    } catch (err) {
      const lock = courseAccessLocked(err);
      if (lock) {
        setAccessLock(lock);
        return;
      }
      dispatch({ type: 'failed', failure: failureFromStatus(httpStatus(err)) });
    }
  }, [slug, cardParam]);

  /** Open a card from the map or next/back. Reloads through the effect on the new ?card value. */
  const openCard = (id: number | null) => setParams(id ? { card: String(id) } : {});
  /** Back to the guided path: drop ?card, or reload when it is already absent. */
  const returnToPath = () => (cardParam ? openCard(null) : void load());

  useEffect(() => {
    void load();
  }, [load]);

  // Keyboard and screen reader users land on the new card after next, back or a map pick.
  useEffect(() => {
    if (state.phase === 'ready' && cardParam) headingRef.current?.focus();
  }, [state.phase, state.card?.id, cardParam]);

  const submit = async () => {
    const card = state.card;
    if (!card) return;
    const answer = card.card_type === 'quiz' ? (structured ?? quizAnswer) : card.card_type === 'action' ? text.trim() : 'completed';
    dispatch({ type: 'submit' });
    try {
      const tapped = masteryUx && card.card_type === 'quiz' && confidence !== null;
      const res = await journeyApi.attempt(slug, card.id, tapped ? { answer, confidence } : { answer });
      dispatch({ type: 'submitted', result: res.data });
    } catch (err) {
      const status = httpStatus(err);
      const lock = courseAccessLocked(err);
      if (lock) {
        setAccessLock(lock);
        return;
      }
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

  if (accessLock) return <CourseAccessLocked body={accessLock} slug={slug} />;

  if (state.phase === 'loading') {
    return <div className="p-8" role="status">{t('learn.loading')}</div>;
  }

  // Flag off or a v1 course: the journey API answers 404, so use the classic player, no error page.
  if (state.phase === 'failed' && state.failure === 'notAvailable') {
    return <Navigate to={`/player/${slug}`} replace />;
  }

  if (state.phase === 'failed') {
    return (
      <main className="max-w-xl mx-auto p-8 space-y-4">
        <SEO title={t('learn.sidebar')} />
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

  // P02: modules whose lessons are all done and whose check is switched on.
  const checks = state.outline?.mastery_check_enabled
    ? (state.outline.modules ?? []).filter(m => m.status === 'completed' || m.status === 'mastered').map(m => ({ id: m.id, title: m.title }))
    : [];
  const card = state.card;
  const tree = state.outline ? buildExploreTree(state.outline, card?.id) : [];
  const { prev, next: following } = neighbours(tree, card?.id);
  const pathCard = flatCards(tree).find(c => c.id === state.outline?.next_card_id);
  const offPath = isOffPath(state.outline, card?.id);
  const blocked = state.lockedReason !== undefined && !state.detail; // picked card is locked: no body to show
  const needsAnswer = card?.card_type === 'quiz' ? quizAnswer === null && structured === null : card?.card_type === 'action' ? !text.trim() : false;
  const result = state.result;
  const locked = state.lockedReason !== undefined;
  const lessons = tree.flatMap(m => m.lessons);
  const lessonIdx = lessons.findIndex(l => l.id === card?.lesson_id);
  const lesson = lessonIdx >= 0 ? lessons[lessonIdx] : null;
  const isFirstCard = !!lesson && lesson.cards[0]?.id === card?.id;
  const isLastCard = !!lesson && lesson.cards[lesson.cards.length - 1]?.id === card?.id;
  const masteryUx = state.outline?.mastery_ux === true; // server flag LEARN_MASTERY_UX_ENABLED
  const hintsOn = hintsEnabled(state.outline); // server flag HINT_LADDERS_ENABLED; off = the old player
  // P02 S2 T08: a worked example for a concept the learner already knows is optional (skip = mark it done).
  const skippable = masteryUx && !result && card?.card_type === 'knowledge' && !!card && (state.outline?.optional_card_ids ?? []).includes(card.id);
  const isMcq = card?.card_type === 'quiz' && (!state.detail?.variant || state.detail.variant === 'mcq');
  const Renderer = getCardRenderer(card?.card_type ?? '', state.detail?.variant, !!state.detail?.experience);

  return (
    <div className="min-h-screen flex flex-col md:flex-row">
      <SEO title={state.outline?.course.title ?? t('learn.sidebar')} />
      <MapSheet>
        {close => <ExploreMap tree={tree} currentLessonId={card?.lesson_id} onOpen={id => { openCard(id); close(); }} />}
      </MapSheet>
      {checks.length > 0 && (
        <ul className="space-y-1 p-4 border-t md:w-72 shrink-0">
          {checks.map((c) => (
            <li key={c.id} className="text-sm">
              <Link className="underline text-teal-700 min-h-11 inline-flex items-center" to={`/learn/${slug}/check/${c.id}`}>
                {t('masteryCheck.link')}: {c.title}
              </Link>
            </li>
          ))}
        </ul>
      )}
      <main className="flex-1 p-6 max-w-2xl space-y-4">
        <h1 className="text-xl font-bold">{state.outline?.course.title}</h1>
        <Button type="button" variant="outline" className="min-h-11" aria-pressed={review} onClick={() => setReview(r => !r)}>
          {review ? t('learn.flow.reviewOff') : t('learn.flow.reviewOn')}
        </Button>
        {review && <ReviewGrid tree={tree} />}
        {!review && offPath && <ReturnToPath nextTitle={pathCard?.title} onReturn={returnToPath} />}
        {!review && !card && <p>{t('learn.allDone')}</p>}
        {!review && card && (
          <section aria-labelledby="learn-card-title" className="space-y-4">
            {lesson && isFirstCard && !result && <LessonStart lesson={lesson} />}
            <span className="text-xs uppercase font-bold tracking-wider">{t(`learn.cardType.${card.card_type}`)}</span>
            <h2 id="learn-card-title" ref={headingRef} tabIndex={-1} className="text-lg font-semibold outline-none">{card.title}</h2>
            {!blocked && <SourcesPanel contentType="card" objectId={card.id} />}
            {skippable && !blocked && (
              <div role="note" className="border border-teal-300 bg-teal-50 dark:bg-teal-900/30 rounded-lg p-3 text-sm space-y-2">
                <strong>{t('learn.optional.title')}</strong>
                <p>{t('learn.optional.body')}</p>
                <Button variant="outline" className="min-h-11" disabled={state.submitting} onClick={() => void submit()}>
                  {t('learn.optional.skip')}
                </Button>
              </div>
            )}
            {!blocked && <Renderer
              key={card.id}
              slug={slug}
              title={card.title}
              cardType={card.card_type}
              detail={state.detail}
              choice={quizAnswer}
              onChoice={setQuizAnswer}
              text={text}
              onText={setText}
              answer={structured}
              onAnswer={setStructured}
              disabled={!!result || state.submitting}
              result={result}
            />}
            {!blocked && hintsOn && (card.card_type === 'quiz' || card.card_type === 'action') && (
              <HintLadder key={`hint-${card.id}`} slug={slug} cardId={card.id} enabled disabled={!!result || state.submitting} onCount={setHintCount} initial={servedHints(state.detail, card.id)} />
            )}
            {!blocked && masteryUx && card.card_type === 'quiz' && !result && !needsAnswer && (
              <ConfidenceTaps value={confidence} onChange={setConfidence} disabled={state.submitting} />
            )}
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
                {masteryUx && <FeedbackPanel slug={slug} result={result} hideReviewLink={isMcq} hintsUsed={hintsOn ? hintCount : 0} hintsAffectCredit={hintsOn && hintsAffectCredit(state.outline)} />}
              </div>
            )}
            {lesson && isLastCard && result && (
              <LessonEnd lesson={lesson} mastery={result.lesson?.mastery ?? lesson.mastery} nextLesson={lessons[lessonIdx + 1] ?? null} />
            )}
            {result ? (
              <Button className="bg-teal-700 hover:bg-teal-800 min-h-11" onClick={returnToPath}>{t('learn.continue')}</Button>
            ) : !blocked && (
              <Button className="bg-teal-700 hover:bg-teal-800 min-h-11" disabled={state.submitting || needsAnswer} onClick={() => void submit()}>
                {state.submitting ? t('learn.submitting') : card.card_type === 'knowledge' ? t('learn.gotIt') : t('learn.submit')}
              </Button>
            )}
            <nav aria-label={t('learn.explore.stepNav')} className="flex justify-between gap-2 pt-2">
              <Button type="button" variant="outline" className="min-h-11" disabled={!prev} onClick={() => prev && openCard(prev.id)}>
                <ChevronLeft className="h-4 w-4 rtl:rotate-180" aria-hidden="true" />{t('learn.explore.back')}
              </Button>
              <Button type="button" variant="outline" className="min-h-11" disabled={!following} onClick={() => following && openCard(following.id)}>
                {t('learn.explore.next')}<ChevronRight className="h-4 w-4 rtl:rotate-180" aria-hidden="true" />
              </Button>
            </nav>
          </section>
        )}
      </main>
    </div>
  );
}
