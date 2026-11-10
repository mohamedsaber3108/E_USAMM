import { useTranslation } from 'react-i18next';
import { useCurrency } from '@/contexts/CurrencyContext';
import { BASE_CURRENCY, formatMoney, formatPriceDecimal, toMinor } from '@/lib/money';
import { formatQuote, isFreeCourse, usableQuote, type CoursePriceSource } from '@/lib/pricing';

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
 *  - EGP selected: the EGP base price (whole number) — or "Free".
 *  - Another currency selected AND the server supplied a usable quote: the
 *    converted price (rate + USD surcharge, rounded up) is the main price and a
 *    second line says the EGP amount that is actually charged. Quotes come from
 *    the backend pricing service (`price_quotes`), never from client-side math.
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

  // Visitor chose another currency and the server has a converted price:
  // show it as THE price, with the EGP amount actually charged underneath.
  if (quote) {
    return (
      <span className="inline-flex flex-col items-start leading-tight">
        <span className={className} title={t('currency.estimateTitle', 'Display-only estimate. You are charged in EGP.')}>
          {formatQuote(quote, lang)}
        </span>
        {!hideEstimate && (
          <span className={estimateClassName}>
            {t('currency.chargedAs', 'Charged as {{amount}}', { amount: baseText })}
          </span>
        )}
      </span>
    );
  }

  return <span className={className}>{baseText}</span>;
}

/** Plain-text variant for places that cannot render JSX (aria-labels, titles). */
export function coursePriceText(course: CoursePriceSource, lang = 'en'): string {
  return formatPriceDecimal(course.price, BASE_CURRENCY, lang);
}

export default CoursePrice;
