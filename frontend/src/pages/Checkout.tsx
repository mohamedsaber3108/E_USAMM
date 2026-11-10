import { useEffect, useState } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ShieldCheck, AlertTriangle, Loader2 } from 'lucide-react';
import SEO from '@/components/SEO';
import { Button } from '@/components/ui/button';
import { coursesApi, paymentsApi } from '@/api';
import { useAuth } from '@/contexts/AuthContext';
import { useCurrency } from '@/contexts/CurrencyContext';
import { formatMoney, toMinor, BASE_CURRENCY } from '@/lib/money';
import { isFreeCourse, usableQuote, type PriceQuotes } from '@/lib/pricing';

type CheckoutItem = {
  id: number; title: string; price: string; currency?: string; pricing_type: string;
  slug?: string; is_free?: boolean; price_quotes?: PriceQuotes;
};

/**
 * Honest checkout / payment-preparation.
 *
 * EGP is the authoritative price. A display-currency estimate may be shown but
 * is clearly labelled as non-settlement. There is NO fake "payment successful"
 * path: if no real payment provider is usable we show a transparent
 * "payment not yet available" state. The real gateway (Bank of Alexandria) is
 * REQUIRES PAYMENT PROVIDER CONFIRMATION.
 */
export default function Checkout() {
  // Courses are addressed by slug; this is the primary paid item today.
  const { slug } = useParams<{ slug?: string }>();
  const { t, i18n } = useTranslation();
  const navigate = useNavigate();
  const { isAuthenticated } = useAuth();
  const { isDisplayOnly, displayCurrency } = useCurrency();

  const [item, setItem] = useState<CheckoutItem | null>(null);
  const [loading, setLoading] = useState(true);
  const [agreeTerms, setAgreeTerms] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [providers, setProviders] = useState<string[]>([]);
  const [result, setResult] = useState<{ kind: 'pending' | 'free' | 'error'; message: string } | null>(null);

  useEffect(() => {
    if (!isAuthenticated) {
      navigate(`/login?redirect=/checkout/${slug}`);
      return;
    }
    let cancelled = false;
    (async () => {
      try {
        const [courseRes, providersRes] = await Promise.all([
          slug ? coursesApi.fetchBySlug(slug) : Promise.resolve(null as any),
          paymentsApi.getProviders().catch(() => ({ data: { providers: [] } })),
        ]);
        if (cancelled) return;
        if (courseRes?.data) {
          setItem(courseRes.data as unknown as CheckoutItem);
        }
        setProviders(providersRes?.data?.providers || []);
      } catch {
        if (!cancelled) setResult({ kind: 'error', message: t('checkout.loadError', 'Could not load this item.') });
      } finally {
        if (!cancelled) setLoading(false);
      }
    })();
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [slug, isAuthenticated]);

  // A provider is "real/usable" only if something beyond manual offline settlement exists.
  const hasRealProvider = providers.some((p) => p !== 'manual');

  const handleProceed = async () => {
    if (!agreeTerms || !item) return;
    setSubmitting(true);
    setResult(null);
    try {
      const res = await paymentsApi.checkout({ item_type: 'course', item_id: item.id });
      const data = res.data;
      if (data.checkout?.free) {
        setResult({ kind: 'free', message: t('checkout.freeGranted', 'Access granted. Enjoy your course!') });
        return;
      }
      if (data.checkout?.redirect_url) {
        window.location.href = data.checkout.redirect_url;
        return;
      }
      // No redirect + not free => provider not actually able to collect payment yet.
      setResult({ kind: 'pending', message: t('checkout.pendingProvider', 'Your order was recorded, but online payment is not yet available. Our team will contact you to complete payment.') });
    } catch (err: any) {
      // 501 = provider not configured/implemented → honest pending state (NOT an error of the user's).
      if (err?.response?.status === 501) {
        setResult({ kind: 'pending', message: t('checkout.pendingProvider', 'Your order was recorded, but online payment is not yet available. Our team will contact you to complete payment.') });
      } else {
        setResult({ kind: 'error', message: err?.response?.data?.detail || t('checkout.checkoutError', 'Checkout could not be completed.') });
      }
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
      </div>
    );
  }

  const price = item?.price ?? '0';
  const isFree = item ? isFreeCourse(item) : true;
  // Course prices are canonical EGP (whole numbers). What the visitor is charged is
  // always this EGP amount; the estimate below is display-only and server-derived.
  const baseText = formatMoney(toMinor(Number(price), BASE_CURRENCY), BASE_CURRENCY, i18n.language, { wholeIfInteger: true });
  const quote = isDisplayOnly ? usableQuote(item?.price_quotes, displayCurrency) : null;

  return (
    <div className="min-h-screen bg-background">
      <SEO title={t('checkout.title', 'Checkout')} description={t('checkout.title', 'Checkout')} url="/checkout" />
      <div className="container mx-auto px-4 py-10 max-w-xl">
        <h1 className="text-2xl font-bold text-foreground mb-6">{t('checkout.title', 'Checkout')}</h1>

        <div className="rounded-2xl border border-border bg-card p-6 shadow-sm">
          {/* Item + price summary */}
          <div className="flex items-start justify-between gap-4 pb-4 border-b border-border">
            <div>
              <p className="font-medium text-foreground">{item?.title || t('checkout.item', 'Item')}</p>
              <p className="text-xs text-muted-foreground mt-0.5">{t('checkout.oneTime', 'One-time purchase')}</p>
            </div>
            <div className="text-right">
              <div className="text-xl font-bold text-foreground">
                {isFree ? t('courses.free', 'Free') : baseText}
              </div>
              {!isFree && quote && (
                <div className="text-xs text-muted-foreground mt-0.5">
                  ≈ {formatMoney(quote.amount_minor as number, displayCurrency, i18n.language)} <span className="opacity-70">({t('currency.estimate', 'est.')})</span>
                </div>
              )}
            </div>
          </div>

          {/* Totals (no discount/coupon/tax configured yet — shown transparently) */}
          <div className="py-4 space-y-2 text-sm border-b border-border">
            <div className="flex justify-between text-muted-foreground">
              <span>{t('checkout.subtotal', 'Subtotal')}</span>
              <span>{isFree ? t('courses.free', 'Free') : baseText}</span>
            </div>
            <div className="flex justify-between font-semibold text-foreground">
              <span>{t('checkout.total', 'Total')}</span>
              <span>{isFree ? t('courses.free', 'Free') : baseText}</span>
            </div>
            <p className="text-[11px] text-muted-foreground pt-1">
              {t('checkout.settlementNote', 'Payment is charged in EGP (the base currency).')}
            </p>
          </div>

          {/* Provider availability — honest state, no fake success */}
          {!isFree && !hasRealProvider && !result && (
            <div className="my-4 flex items-start gap-2 rounded-lg bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-900 p-3 text-sm text-amber-800 dark:text-amber-300">
              <AlertTriangle className="h-4 w-4 mt-0.5 shrink-0" />
              <span>{t('checkout.providerUnavailable', 'Online card payment is not yet available. You can place the order and our team will arrange payment, or check back soon.')}</span>
            </div>
          )}

          {/* Result states */}
          {result && (
            <div className={`my-4 rounded-lg p-3 text-sm ${result.kind === 'error' ? 'bg-destructive/10 text-destructive' : 'bg-primary/10 text-primary'}`}>
              {result.message}
              {result.kind === 'free' && item?.slug && (
                <div className="mt-2">
                  <Link to={`/player/${item.slug}`} className="font-medium underline">{t('checkout.startLearning', 'Start learning')} →</Link>
                </div>
              )}
            </div>
          )}

          {/* Legal acceptance */}
          {!result && (
            <>
              <label className="my-4 flex items-start gap-2.5 text-sm text-muted-foreground cursor-pointer">
                <input
                  type="checkbox"
                  checked={agreeTerms}
                  onChange={(e) => setAgreeTerms(e.target.checked)}
                  className="mt-0.5 h-4 w-4 rounded border-border text-primary focus:ring-2 focus:ring-primary/40"
                />
                <span>
                  {t('checkout.acceptPrefix', 'I agree to the')}{' '}
                  <Link to="/legal/payment-terms" target="_blank" className="text-primary hover:underline">{t('pricing.paymentTerms', 'Payment Terms')}</Link>,{' '}
                  <Link to="/legal/refund" target="_blank" className="text-primary hover:underline">{t('pricing.refundPolicy', 'Refund & Cancellation Policy')}</Link>{' '}
                  {t('legalConsent.and', 'and')}{' '}
                  <Link to="/legal/terms" target="_blank" className="text-primary hover:underline">{t('pricing.termsOfService', 'Terms of Service')}</Link>.
                </span>
              </label>

              <Button className="w-full" disabled={!agreeTerms || submitting} onClick={handleProceed}>
                {submitting
                  ? t('checkout.processing', 'Processing…')
                  : isFree
                    ? t('checkout.enrollFree', 'Get free access')
                    : hasRealProvider
                      ? t('checkout.proceed', 'Proceed to payment')
                      : t('checkout.placeOrder', 'Place order')}
              </Button>

              <p className="mt-3 flex items-center justify-center gap-1.5 text-[11px] text-muted-foreground">
                <ShieldCheck className="h-3.5 w-3.5" />
                {t('checkout.securityNote', 'We never store your full card details.')}
              </p>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
