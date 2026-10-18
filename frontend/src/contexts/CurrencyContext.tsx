import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { fxApi, type FxRate } from '@/api';
import { BASE_CURRENCY, formatMoney } from '@/lib/money';

/**
 * Display-currency context.
 *
 * CANONICAL RULE: EGP is the base/settlement currency. This context ONLY changes
 * how prices are DISPLAYED. It never mutates a base amount and never settles.
 *
 * No compounding: `convertFromBase` always takes the ORIGINAL base (EGP) minor
 * amount and applies the rate once. Switching display currency repeatedly can
 * never compound, because every conversion starts from the base amount the
 * caller passes in — not from a previously-converted value.
 *
 * Fallback: if the selected currency has no available rate, we display the base
 * (EGP) amount and flag `converted=false` so the UI can label it honestly.
 */

interface Converted {
  displayMinor: number;
  displayCurrency: string;
  converted: boolean;       // false => showing EGP base (no rate available)
  rate: number | null;
}

interface CurrencyContextValue {
  displayCurrency: string;
  baseCurrency: string;
  setDisplayCurrency: (c: string) => void;
  availableCurrencies: string[];
  ratesLoaded: boolean;
  /** Convert an EGP base minor amount into the selected display currency. */
  convertFromBase: (baseMinor: number) => Converted;
  /** Format an EGP base minor amount in the selected display currency + lang. */
  formatFromBase: (baseMinor: number, lang?: string) => string;
  /** True when the selected currency is a display-only estimate (not EGP base). */
  isDisplayOnly: boolean;
}

const STORAGE_KEY = 'usam_display_currency';

const CurrencyContext = createContext<CurrencyContextValue | null>(null);

export function CurrencyProvider({ children }: { children: React.ReactNode }) {
  const [displayCurrency, setDisplayCurrencyState] = useState<string>(() => {
    if (typeof window !== 'undefined') {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved) return saved.toUpperCase();
    }
    return BASE_CURRENCY; // EGP default
  });

  const [rates, setRates] = useState<Record<string, { rate: number; available: boolean }>>({});
  const [availableCurrencies, setAvailableCurrencies] = useState<string[]>([BASE_CURRENCY]);
  const [ratesLoaded, setRatesLoaded] = useState(false);

  // Fetch display rates once. Best-effort: on failure we stay on EGP base.
  useEffect(() => {
    let cancelled = false;
    fxApi
      .getRates()
      .then((res) => {
        if (cancelled) return;
        const map: Record<string, { rate: number; available: boolean }> = {};
        const currencies: string[] = [];
        (res.data.rates || []).forEach((r: FxRate) => {
          currencies.push(r.currency);
          map[r.currency] = {
            rate: r.rate ? parseFloat(r.rate) : 1,
            available: r.available,
          };
        });
        setRates(map);
        if (currencies.length) setAvailableCurrencies(currencies);
      })
      .catch(() => { /* offline / no rates — EGP base only */ })
      .finally(() => { if (!cancelled) setRatesLoaded(true); });
    return () => { cancelled = true; };
  }, []);

  const setDisplayCurrency = useCallback((c: string) => {
    const cur = (c || BASE_CURRENCY).toUpperCase();
    setDisplayCurrencyState(cur);
    try { localStorage.setItem(STORAGE_KEY, cur); } catch { /* ignore */ }
  }, []);

  const convertFromBase = useCallback((baseMinor: number): Converted => {
    // Base currency selected -> exact, no conversion.
    if (displayCurrency === BASE_CURRENCY) {
      return { displayMinor: baseMinor, displayCurrency: BASE_CURRENCY, converted: false, rate: null };
    }
    const entry = rates[displayCurrency];
    // No/unavailable rate -> fall back to EGP base (honest).
    if (!entry || !entry.available || !entry.rate || entry.rate <= 0) {
      return { displayMinor: baseMinor, displayCurrency: BASE_CURRENCY, converted: false, rate: null };
    }
    // Convert FROM the canonical base amount (never from a prior result).
    // Minor units are 2-decimal for all supported currencies, so scale directly.
    const displayMinor = Math.round(baseMinor * entry.rate);
    return { displayMinor, displayCurrency, converted: true, rate: entry.rate };
  }, [displayCurrency, rates]);

  const formatFromBase = useCallback((baseMinor: number, lang = 'en'): string => {
    const c = convertFromBase(baseMinor);
    return formatMoney(c.displayMinor, c.displayCurrency, lang);
  }, [convertFromBase]);

  const value: CurrencyContextValue = {
    displayCurrency,
    baseCurrency: BASE_CURRENCY,
    setDisplayCurrency,
    availableCurrencies,
    ratesLoaded,
    convertFromBase,
    formatFromBase,
    isDisplayOnly: displayCurrency !== BASE_CURRENCY,
  };

  return <CurrencyContext.Provider value={value}>{children}</CurrencyContext.Provider>;
}

export function useCurrency(): CurrencyContextValue {
  const ctx = useContext(CurrencyContext);
  if (!ctx) throw new Error('useCurrency must be used within CurrencyProvider');
  return ctx;
}
