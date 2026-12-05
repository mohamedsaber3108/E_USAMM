import type { KeyboardEvent } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import type { CardRendererProps } from './types';
import { localizedDetails } from './DefaultCard';

/**
 * Multiple choice. The answer key is never read here: the server grades.
 * After a result, per_option_feedback and review_card_id are shown when the server sent them.
 */
export default function McqCard({ slug, title, detail, choice, onChoice, disabled, result }: CardRendererProps) {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const body = isAr && detail?.content_ar ? detail.content_ar : detail?.content;
  const details = localizedDetails(detail, isAr);
  const options = Array.isArray(details.options) ? (details.options as string[]) : [];
  const feedback = Array.isArray(result?.per_option_feedback) ? result.per_option_feedback : [];
  const explanation = result && typeof details.explanation === 'string' ? details.explanation : '';
  const reviewId = result && result.is_correct === false ? result.review_card_id : null;

  // Arrow keys move the selection (radio group behaviour); Enter and Space click the focused button.
  const onKeyDown = (e: KeyboardEvent<HTMLButtonElement>, i: number) => {
    if (disabled || options.length === 0) return;
    const rtl = document.dir === 'rtl' || isAr;
    let next = i;
    if (e.key === 'ArrowDown' || e.key === (rtl ? 'ArrowLeft' : 'ArrowRight')) next = (i + 1) % options.length;
    else if (e.key === 'ArrowUp' || e.key === (rtl ? 'ArrowRight' : 'ArrowLeft')) next = (i - 1 + options.length) % options.length;
    else return;
    e.preventDefault();
    onChoice(next);
    const group = e.currentTarget.parentElement;
    (group?.querySelectorAll('[role="radio"]')[next] as HTMLElement | undefined)?.focus();
  };

  return (
    <div className="space-y-4">
      {body && <p className="leading-relaxed">{body}</p>}
      {options.length > 0 && (
        <div role="radiogroup" aria-label={title} className="space-y-2">
          {options.map((opt, i) => (
            <div key={i}>
              <button
                type="button"
                role="radio"
                aria-checked={choice === i}
                tabIndex={choice === i || (choice === null && i === 0) ? 0 : -1}
                disabled={disabled}
                onClick={() => onChoice(i)}
                onKeyDown={e => onKeyDown(e, i)}
                className={`block w-full text-start border rounded-lg p-3 text-sm min-h-11 ${choice === i ? 'border-teal-600 bg-teal-50 dark:bg-teal-900/30' : ''}`}
              >
                {opt}
              </button>
              {feedback[i] && <p className="text-sm mt-1 ps-3 text-muted-foreground">{feedback[i]}</p>}
            </div>
          ))}
        </div>
      )}
      {explanation && (
        <p className="text-sm leading-relaxed whitespace-pre-line">
          <strong>{t('learn.mcq.explanation')}: </strong>{explanation}
        </p>
      )}
      {reviewId != null && (
        <Link className="underline text-teal-700 min-h-11 inline-block text-sm" to={`/learn/${slug}?card=${reviewId}`}>
          {t('learn.mcq.reviewCard')}
        </Link>
      )}
    </div>
  );
}
