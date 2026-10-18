import { useTranslation } from 'react-i18next';
import { Coins } from 'lucide-react';
import { useCurrency } from '@/contexts/CurrencyContext';

/**
 * Display-currency selector. EGP (base) is the default and the only settlement
 * currency; other options are display-only estimates. Switching never changes
 * stored/settled prices. Bilingual + RTL-safe (uses native select).
 */
export default function CurrencySelector({ className = '' }: { className?: string }) {
  const { t } = useTranslation();
  const { displayCurrency, setDisplayCurrency, availableCurrencies, baseCurrency } = useCurrency();

  // Only show the selector if more than the base currency is actually available.
  if (!availableCurrencies || availableCurrencies.length <= 1) return null;

  return (
    <label className={`inline-flex items-center gap-1.5 text-sm ${className}`}>
      <Coins className="h-4 w-4 text-muted-foreground" aria-hidden="true" />
      <span className="sr-only">{t('currency.selectLabel', 'Display currency')}</span>
      <select
        value={displayCurrency}
        onChange={(e) => setDisplayCurrency(e.target.value)}
        aria-label={t('currency.selectLabel', 'Display currency')}
        className="bg-transparent border border-border rounded-md px-2 py-1 text-sm text-foreground focus:outline-none focus:ring-2 focus:ring-primary/40 cursor-pointer"
      >
        {availableCurrencies.map((c) => (
          <option key={c} value={c}>
            {c}{c === baseCurrency ? ` · ${t('currency.base', 'base')}` : ''}
          </option>
        ))}
      </select>
    </label>
  );
}
