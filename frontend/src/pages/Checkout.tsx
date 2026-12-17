import { useEffect, useState } from 'react';
import { useParams, useNavigate, useSearchParams, Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ShieldCheck, AlertTriangle, Loader2 } from 'lucide-react';
import SEO from '@/components/SEO';
import { Button } from '@/components/ui/button';
import { coursesApi, paymentsApi } from '@/api';
import { useAuth } from '@/contexts/AuthContext';
import { useCurrency } from '@/contexts/CurrencyContext';
import { isAuthFlowOn, loginUrlWithRedirect } from '@/lib/wtAuthFlow';
import { formatMoney, toMinor, BASE_CURRENCY } from '@/lib/money';
import { formatQuote, isFreeCourse, usableQuote, type PriceQuotes } from '@/lib/pricing';

type CheckoutItem = {
  id: number; title: string; price: string; currency?: string; pricing_type: string;
  slug?: string; is_free?: boolean; price_quotes?: PriceQuotes;
};

const PROMO_REFUSALS: Record<string, string> = {
  promo_expired: 'checkout.promoExpired',
  promo_used_up: 'checkout.promoUsedUp',
  promo_not_for_item: 'checkout.promoNotForItem',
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
  const [searchParams] = useSearchParams();
  const { isAuthenticated } = useAuth();
  const { isDisplayOnly, displayCurrency } = useCurrency();

  const [item, setItem] = useState<CheckoutItem | null>(null);
  const [loading, setLoading] = useState(true);
  const [agreeTerms, setAgreeTerms] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [providers, setProviders] = useState<string[]>([]);
  const [promoEnabled, setPromoEnabled] = useState(false);
  const [promoInput, setPromoInput] = useState('');
  const [promoChecking, setPromoChecking] = useState(false);
  // false, or the i18n key of the refusal text (the server's `code` picks it).
  const [promoError, setPromoError] = useState<string | false>(false);
  const [promo, setPromo] = useState<{ code: string; original: string; discount: string; final: string } | null>(null);
  const [result, setResult] = useState<{ kind: 'pending' | 'free' | 'error'; message: string } | null>(null);

  useEffect(() => {
    if (!isAuthenticated) {
      navigate(isAuthFlowOn() ? loginUrlWithRedirect(slug ? `/checkout/${slug}` : '/checkout') : `/login?redirect=/checkout/${slug}`);
      return;
    }
    let cancelled = false;
    (async () => {
      try {
        const courseRes = slug ? await coursesApi.fetchBySlug(slug) : (null as any);
        // The item id lets the server apply a per-item promo-field override.
        const providersRes = await paymentsApi
          .getProviders(courseRes?.data?.id ? { item_type: 'course', item_id: courseRes.data.id } : undefined)
          .catch(() => ({ data: { providers: [] as string[], promo_enabled: false, promo_field_visible: true } }));
        if (cancelled) return;
        if (courseRes?.data) {
          setItem(courseRes.data as unknown as CheckoutItem);
          // Funnel step "price shown" (P07-S2-T14). The server drops it while its flag is off.
          try {
            void paymentsApi.reportPricingViewed('course', (courseRes.data as unknown as CheckoutItem).id).catch(() => {});
          } catch { /* reporting must never break the page */ }
        }
        setProviders(providersRes?.data?.providers || []);
        // Hidden by the admin switch (global or per item): same as the engine being off.
        setPromoEnabled(providersRes?.data?.promo_enabled === true && providersRes?.data?.promo_field_visible !== false);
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

  const applyPromo = async (fromLink?: string) => {
    const code = (fromLink ?? promoInput).trim();
    if (!code || !item) return;
    setPromoChecking(true);
    setPromoError(false);
    try {
      const res = await paymentsApi.previewPromo({ item_type: 'course', item_id: item.id, promo_code: code });
      setPromo({ code, original: res.data.original, discount: res.data.discount, final: res.data.final });
    } catch (err: any) {
      setPromo(null);
      if (err?.response?.status === 404) setPromoEnabled(false); // engine switched off
      else setPromoError(PROMO_REFUSALS[err?.response?.data?.code] || 'checkout.promoInvalid'); // unknown codes stay generic
    } finally {
      setPromoChecking(false);
    }
  };

  // Auto-apply link /checkout/<slug>?promo=CODE (P24-A4-T4). It only fills the field and asks the
  // server to price it, once. The server still validates the code again when the order is made.
  const [linkTried, setLinkTried] = useState(false);
  useEffect(() => {
    const fromLink = (searchParams.get('promo') || '').trim().slice(0, 50);
    if (linkTried || !fromLink || !item || !promoEnabled) return;
    setLinkTried(true);
    setPromoInput(fromLink);
    void applyPromo(fromLink);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [item, promoEnabled, linkTried]);

  const removePromo = () => {
    setPromo(null);
    setPromoInput('');
    setPromoError(false);
  };

  const goToResult = (orderId: number) => {
    const course = item?.slug ? `?course=${encodeURIComponent(item.slug)}` : '';
    navigate(`/checkout/result/${orderId}${course}`, { replace: true });
  };

  const handleProceed = async () => {
    if (!agreeTerms || !item) return;
    setSubmitting(true);
    setResult(null);
    try {
      const res = await paymentsApi.checkout({ item_type: 'course', item_id: item.id, ...(promo ? { promo_code: promo.code } : {}) });
      const data = res.data;
      if (data.checkout?.redirect_url) {
        window.location.href = data.checkout.redirect_url;
        return;
      }
      // Free grant, or no provider redirect: show the result page for this order.
      if (data.order?.id) {
        goToResult(data.order.id);
        return;
      }
      if (data.checkout?.free) {
        setResult({ kind: 'free', message: t('checkout.freeGranted', 'Access granted. Enjoy your course!') });
        return;
      }
      // No order id + not free => provider not actually able to collect payment yet.
      setResult({ kind: 'pending', message: t('checkout.pendingProvider', 'Your order was recorded, but online payment is not yet available. Our team will contact you to complete payment.') });
    } catch (err: any) {
      // 501 = provider not configured/implemented → honest pending state (NOT an error of the user's).
      if (err?.response?.status === 501) {
        const orderId = err?.response?.data?.order?.id;
        if (orderId) {
          goToResult(orderId);
          return;
        }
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
  const promoMoney = (v: string) =>
    formatMoney(toMinor(Number(v), BASE_CURRENCY), BASE_CURRENCY, i18n.language, { wholeIfInteger: true });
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
            <div className="text-end">
              <div className="text-xl font-bold text-foreground">
                {isFree ? t('courses.free', 'Free') : quote ? formatQuote(quote, i18n.language) : baseText}
              </div>
              {!isFree && quote && (
                <div className="text-xs text-muted-foreground mt-0.5">
                  {t('currency.chargedAs', 'Charged as {{amount}}', { amount: baseText })}
                </div>
              )}
            </div>
          </div>

          {/* Promo code: only while the server says the promo engine is on */}
          {promoEnabled && !isFree && !result && (
            <div className="py-4 border-b border-border text-sm">
              <label htmlFor="promo-code" className="block mb-1.5 text-muted-foreground">
                {t('checkout.promoLabel', 'Promo code')}
              </label>
              <div className="flex gap-2">
                <input
                  id="promo-code"
                  type="text"
                  dir="ltr"
                  autoComplete="off"
                  maxLength={50}
                  value={promoInput}
                  disabled={!!promo}
                  onChange={(e) => { setPromoInput(e.target.value); setPromoError(false); }}
                  className="flex-1 rounded-md border border-border bg-background px-3 py-2 text-start"
                />
                {promo ? (
                  <Button type="button" variant="outline" onClick={removePromo}>{t('checkout.promoRemove', 'Remove')}</Button>
                ) : (
                  <Button type="button" variant="outline" disabled={!promoInput.trim() || promoChecking} onClick={() => applyPromo()}>
                    {promoChecking ? t('checkout.promoChecking', 'Checking…') : t('checkout.promoApply', 'Apply')}
                  </Button>
                )}
              </div>
              {promoError && (
                <p role="alert" className="mt-2 text-destructive">
                  {t(promoError, 'This promo code cannot be used.')}
                </p>
              )}
            </div>
          )}

          {/* Totals (tax not configured yet; a promo discount is shown when applied) */}
          <div className="py-4 space-y-2 text-sm border-b border-border">
            <div className="flex justify-between text-muted-foreground">
              <span>{promo ? t('checkout.promoOriginal', 'Original price') : t('checkout.subtotal', 'Subtotal')}</span>
              <span>{isFree ? t('courses.free', 'Free') : promo ? promoMoney(promo.original) : baseText}</span>
            </div>
            {promo && (
              <div className="flex justify-between text-primary">
                <span>{t('checkout.promoDiscount', 'Discount')}</span>
                <span>{`− ${promoMoney(promo.discount)}`}</span>
              </div>
            )}
            <div className="flex justify-between font-semibold text-foreground">
              <span>{promo ? t('checkout.promoFinal', 'Final price') : t('checkout.total', 'Total')}</span>
              <span>{isFree ? t('courses.free', 'Free') : promo ? promoMoney(promo.final) : baseText}</span>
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
