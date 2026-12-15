import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import type { JourneyAttemptResult } from '@/api';

interface Props {
  slug: string;
  result: JourneyAttemptResult;
  /** The multiple-choice card draws its own review link, so the panel skips it there. */
  hideReviewLink?: boolean;
  /** P27-04b: hint steps the learner opened on this card. Display only; the server counts for grading. 0 or absent: no note. */
  hintsUsed?: number;
  /** Outline `hints_affect_credit`: true only in live weights mode. Off or shadow: the "counts less" sentence is never shown. */
  hintsAffectCredit?: boolean;
}

/**
 * P02 S2 T06: what comes after the answer and its why (the page and the card already show the why):
 * the next step, a link back to the card that taught it, and how mastery moved. Reads only the attempt response.
 */
export default function FeedbackPanel({ slug, result, hideReviewLink, hintsUsed = 0, hintsAffectCredit = false }: Props) {
  const { t } = useTranslation();
  const wrong = result.is_correct === false;
  const reviewId = wrong && Number.isInteger(result.review_card_id) ? result.review_card_id : null;
  const hint = wrong ? result.next_step?.hint : '';
  const md = result.mastery_delta;
  const pct = md ? Math.round(Math.abs(md.delta) * 100) : 0;
  let mastery = '';
  if (md) {
    mastery = md.delta > 0 ? t('learn.feedback.masteryUp', { pct }) : md.delta < 0 ? t('learn.feedback.masteryDown', { pct }) : t('learn.feedback.masterySame');
  }
  return (
    <div data-testid="feedback-panel" className="space-y-2 text-sm">
      {hint && <p><strong>{t('learn.feedback.nextStep')}: </strong>{hint}</p>}
      {reviewId != null && !hideReviewLink && (
        <Link className="underline text-teal-700 min-h-11 inline-block" to={`/learn/${slug}?card=${reviewId}`}>
          {t('learn.feedback.reviewLink')}
        </Link>
      )}
      {mastery && <p>{mastery}</p>}
      {hintsUsed > 0 && (
        <p data-testid="hints-used-note">
          {t('p27Hints.usedNote', { count: hintsUsed })}
          {hintsAffectCredit && <> {t('p27Hints.creditNote')}</>}
        </p>
      )}
      {md?.mastered && <p className="font-semibold">{t('learn.feedback.mastered')}</p>}
      {md?.misconception && <p role="note" className="text-amber-800">{t('learn.feedback.misconception')}</p>}
    </div>
  );
}
