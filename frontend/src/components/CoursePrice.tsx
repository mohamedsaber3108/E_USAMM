import { useTranslation } from 'react-i18next';
import { useCurrency } from '@/contexts/CurrencyContext';
import { BASE_CURRENCY, formatMoney, formatPriceDecimal, toMinor } from '@/lib/money';
import { isFreeCourse, usableQuote, type CoursePriceSource } from '@/lib/pricing';

interface CoursePriceProps {
  course: CoursePriceSource;
  /** Class for the primary (authoritative EGP) price line. */
  className?: string;
  /** Class for the "free" label. Defaults to the primary class. */
  freeClassName?: string;
  /** Class for the secondary estimate line. */
  estimateClassName?: string;
  /** Hide the secondary estimate (e.g. where space is tight). */
  hideEstimate?: boolean;
}

/**
 * The ONE place a course price is rendered.
 *
 *  - Primary line: the authoritative EGP base price (whole number) — or "Free".
 *  - If the visitor chose another display currency AND the server supplied a
 *    usable quote for it, a secondary "≈ …  (est.)" line shows the derived
 *    amount. Quotes come from the backend pricing service (`price_quotes`),
 *    never from client-side math on the base price.
 *  - If no rate is available the estimate is simply omitted: EGP is shown
 *    (safe fallback), never an invented number.
 */
export function CoursePrice({
  course, className = '', freeClassName, estimateClassName = 'text-xs font-normal text-muted-foreground', hideEstimate,
}: CoursePriceProps) {
  const { t, i18n } = useTranslation();
  const { displayCurrency } = useCurrency();
  const lang = i18n.language;

  if (isFreeCourse(course)) {
    return <span className={freeClassName ?? className}>{t('courses.free')}</span>;
  }

  const baseText = formatMoney(toMinor(Number(course.price), BASE_CURRENCY), BASE_CURRENCY, lang, { wholeIfInteger: true });
  const quote = displayCurrency !== BASE_CURRENCY ? usableQuote(course.price_quotes, displayCurrency) : null;

  return (
    <span className="inline-flex flex-col items-start leading-tight">
      <span className={className}>{baseText}</span>
      {quote && !hideEstimate && (
        <span className={estimateClassName} title={t('currency.estimateTitle', 'Display-only estimate. You are charged in EGP.')}>
          ≈ {formatMoney(quote.amount_minor as number, displayCurrency, lang)}{' '}
          <span className="opacity-70">({t('currency.estimate', 'est.')})</span>
        </span>
      )}
    </span>
  );
}

/** Plain-text variant for places that cannot render JSX (aria-labels, titles). */
export function coursePriceText(course: CoursePriceSource, lang = 'en'): string {
  return formatPriceDecimal(course.price, BASE_CURRENCY, lang);
}

export default CoursePrice;
