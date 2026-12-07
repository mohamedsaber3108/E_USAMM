import { useCallback, useEffect, useState } from 'react';
import { Link, useParams, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { CheckCircle2, Clock, XCircle, Loader2 } from 'lucide-react';
import SEO from '@/components/SEO';
import { Button } from '@/components/ui/button';
import { paymentsApi, type PaymentOrder } from '@/api';
import { formatMoney, toMinor } from '@/lib/money';

export type ResultKind = 'success' | 'pending' | 'failed' | 'unknown';

/** The state comes from the order status the server returns, never from the URL. */
export function resultKind(status: string): ResultKind {
  if (status === 'paid') return 'success';
  if (status === 'failed' || status === 'cancelled' || status === 'expired') return 'failed';
  if (['created', 'pending', 'authorized', 'requires_action', 'processing'].includes(status)) return 'pending';
  return 'unknown'; // refunded, disputed, ...: this page makes no claim about them
}

/** Payment result for one order: success, pending or failed. Reads GET /payments/orders/:id/. */
export default function PaymentResult() {
  const { orderId } = useParams<{ orderId: string }>();
  const [search] = useSearchParams();
  const { t, i18n } = useTranslation();
  const [order, setOrder] = useState<PaymentOrder | null>(null);
  const [loading, setLoading] = useState(true);
  const [failed, setFailed] = useState(false);

  // Only used to build the "go to the course" link. It never decides the state.
  const courseSlug = search.get('course');

  const load = useCallback(async () => {
    const id = Number(orderId);
    if (!Number.isInteger(id) || id < 1) {
      setFailed(true);
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      const res = await paymentsApi.getOrder(id);
      setOrder(res.data);
      setFailed(false);
    } catch {
      setFailed(true);
    } finally {
      setLoading(false);
    }
  }, [orderId]);

  useEffect(() => {
    load();
  }, [load]);

  const dir = (i18n.language || 'en').toLowerCase().startsWith('ar') ? 'rtl' : 'ltr';

  if (loading) {
    return (
      <div dir={dir} className="min-h-[60vh] flex flex-col items-center justify-center gap-2" role="status">
        <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
        <span className="text-sm text-muted-foreground">{t('paymentResult.loading', 'Loading your order…')}</span>
      </div>
    );
  }

  const kind: ResultKind = order ? resultKind(order.status) : 'unknown';
  const dashboardLink = (
    <Button asChild variant="outline">
      <Link to="/dashboard">{t('paymentResult.toDashboard', 'Back to dashboard')}</Link>
    </Button>
  );

  let icon = <Clock className="h-10 w-10 text-amber-600" aria-hidden="true" />;
  let title = '';
  let body = '';
  let actions: JSX.Element | null = null;

  if (!order || kind === 'unknown') {
    title = t('paymentResult.loadError', 'We could not load this order. Please check your orders later or contact support.');
    actions = dashboardLink;
  } else if (kind === 'success') {
    icon = <CheckCircle2 className="h-10 w-10 text-green-600" aria-hidden="true" />;
    title = t('paymentResult.successTitle', 'Payment received');
    body = order.entitlement_granted
      ? t('paymentResult.successBody', 'Your order is paid. You now have access.')
      : t('paymentResult.successNoAccess', 'Your order is paid. Access is being set up and will appear shortly.');
    actions = (
      <>
        {courseSlug && (
          <Button asChild>
            <Link to={`/courses/${encodeURIComponent(courseSlug)}`}>{t('paymentResult.toCourse', 'Go to the course')}</Link>
          </Button>
        )}
        {dashboardLink}
      </>
    );
  } else if (kind === 'pending') {
    title = t('paymentResult.pendingTitle', 'Order received, payment not finished');
    body = order.provider === 'manual'
      ? t('paymentResult.pendingManualBody', 'Your order was recorded. Our team will contact you to arrange payment. Access starts after payment is confirmed. You do not need to pay again.')
      : t('paymentResult.pendingOnlineBody', 'We are waiting for the payment provider to confirm your payment. This can take a few minutes. Refresh this page to check.');
    actions = (
      <>
        <Button type="button" onClick={load}>{t('paymentResult.pendingRefresh', 'Check again')}</Button>
        {courseSlug && (
          <Button asChild variant="outline">
            <Link to={`/courses/${encodeURIComponent(courseSlug)}`}>{t('paymentResult.toCourse', 'Go to the course')}</Link>
          </Button>
        )}
        {dashboardLink}
      </>
    );
  } else {
    icon = <XCircle className="h-10 w-10 text-destructive" aria-hidden="true" />;
    title = t('paymentResult.failedTitle', 'Payment did not go through');
    body = order.status === 'cancelled'
      ? t('paymentResult.failedCancelled', 'This order was cancelled. No access was granted.')
      : order.status === 'expired'
        ? t('paymentResult.failedExpired', 'This order expired before payment. No access was granted.')
        : t('paymentResult.failedBody', 'No access was granted. You can try again from the course page.');
    actions = (
      <>
        {courseSlug && (
          <Button asChild>
            <Link to={`/checkout/${encodeURIComponent(courseSlug)}`}>{t('paymentResult.tryAgain', 'Try again')}</Link>
          </Button>
        )}
        {courseSlug && (
          <Button asChild variant="outline">
            <Link to={`/courses/${encodeURIComponent(courseSlug)}`}>{t('paymentResult.toCourse', 'Go to the course')}</Link>
          </Button>
        )}
        {dashboardLink}
      </>
    );
  }

  return (
    <div dir={dir} className="min-h-screen bg-background" data-result={kind} data-testid="payment-result">
      <SEO title={t('checkout.title', 'Checkout')} description={t('checkout.title', 'Checkout')} url="/checkout/result" />
      <div className="container mx-auto px-4 py-10 max-w-xl">
        <div className="rounded-2xl border border-border bg-card p-6 shadow-sm text-center">
          <div className="flex justify-center mb-3">{icon}</div>
          <h1 className="text-xl font-bold text-foreground" role={kind === 'failed' ? 'alert' : undefined}>{title}</h1>
          {body && <p className="mt-2 text-sm text-muted-foreground">{body}</p>}

          {order && kind !== 'unknown' && (
            <dl className="mt-5 space-y-2 text-sm text-start border-t border-border pt-4">
              {order.reference && (
                <div className="flex justify-between gap-4">
                  <dt className="text-muted-foreground">{t('paymentResult.orderRef', 'Order')}</dt>
                  <dd className="font-medium text-foreground" dir="ltr">{order.reference}</dd>
                </div>
              )}
              {order.item_label && (
                <div className="flex justify-between gap-4">
                  <dt className="text-muted-foreground">{t('paymentResult.item', 'Item')}</dt>
                  <dd className="font-medium text-foreground">{order.item_label}</dd>
                </div>
              )}
              {order.amount != null && order.currency && (
                <div className="flex justify-between gap-4">
                  <dt className="text-muted-foreground">{t('paymentResult.amount', 'Amount')}</dt>
                  <dd className="font-medium text-foreground">
                    {formatMoney(toMinor(order.amount, order.currency), order.currency, i18n.language, { wholeIfInteger: true })}
                  </dd>
                </div>
              )}
            </dl>
          )}

          <div className="mt-6 flex flex-wrap justify-center gap-2">{actions}</div>
        </div>
      </div>
    </div>
  );
}
