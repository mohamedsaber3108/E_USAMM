import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import SEO from '@/components/SEO';
import { Button } from '@/components/ui/button';
import adminApi, { type PromoImpact } from '@/api/admin';

/**
 * Promo batch tools (P07-S2-T11). The server decides everything: it answers 404
 * while PROMO_BATCH_TOOLS_ENABLED is off and 403 without the pricing permission.
 * The impact numbers are the server's integer minor units, shown through its display strings.
 */

type Status = 'ok' | 'off' | 'forbidden';

const FIELD = 'w-full rounded-md border border-border bg-background px-3 py-2 text-sm';

export default function AdminPromoCodes() {
  const { t, i18n } = useTranslation();
  const ar = i18n.language === 'ar';
  const [form, setForm] = useState({
    prefix: '', count: '10', discount_type: 'percent', discount_value: '10',
    min_order_amount: '0', max_uses: '1', per_user_limit: '1', days: '30',
  });
  const [status, setStatus] = useState<Status>('ok');
  const [impact, setImpact] = useState<PromoImpact | null>(null);
  const [codes, setCodes] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);

  const set = (key: keyof typeof form) => (e: { target: { value: string } }) =>
    setForm((f) => ({ ...f, [key]: e.target.value }));

  const handleError = (err: any) => {
    const code = err?.response?.status;
    if (code === 404) setStatus('off');
    else if (code === 403) setStatus('forbidden');
    else toast.error(err?.response?.data?.detail || t('promoBatch.failed'));
  };

  const preview = async () => {
    setBusy(true);
    try {
      const res = await adminApi.promoBatch.impact({
        discount_type: form.discount_type, discount_value: form.discount_value,
        min_order_amount: form.min_order_amount, days: Number(form.days),
      });
      setImpact(res.data);
    } catch (err) { handleError(err); } finally { setBusy(false); }
  };

  const generate = async () => {
    setBusy(true);
    try {
      const res = await adminApi.promoBatch.create({
        prefix: form.prefix, count: Number(form.count), discount_type: form.discount_type,
        discount_value: form.discount_value, min_order_amount: form.min_order_amount,
        max_uses: Number(form.max_uses), per_user_limit: Number(form.per_user_limit),
      });
      setCodes(res.data.codes);
      toast.success(t('promoBatch.created', { count: res.data.count }));
    } catch (err) { handleError(err); } finally { setBusy(false); }
  };

  const copyAll = async () => {
    try {
      await navigator.clipboard.writeText(codes.join('\n'));
      toast.success(t('promoBatch.copied'));
    } catch { /* clipboard may be blocked; the codes stay on screen */ }
  };

  const field = (key: keyof typeof form, label: string, type = 'text') => (
    <label className="block space-y-1 text-sm">
      <span className="text-muted-foreground">{label}</span>
      <input className={FIELD} type={type} value={form[key]} onChange={set(key)} dir="ltr" />
    </label>
  );

  const money = (m: { display_en: string; display_ar: string }) => (ar ? m.display_ar : m.display_en);

  return (
    <div className="space-y-6 p-4 sm:p-6" dir={ar ? 'rtl' : 'ltr'}>
      <SEO title={t('promoBatch.title')} />
      <header>
        <h1 className="text-2xl font-semibold">{t('promoBatch.title')}</h1>
        <p className="text-sm text-muted-foreground">{t('promoBatch.intro')}</p>
        <p className="mt-1 text-sm">{t('promoBatch.rule')}</p>
      </header>

      {status === 'off' && <p role="status">{t('promoBatch.off')}</p>}
      {status === 'forbidden' && <p role="alert">{t('promoBatch.forbidden')}</p>}

      {status === 'ok' && (
        <>
          <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {field('prefix', t('promoBatch.prefix'))}
            {field('count', t('promoBatch.count'), 'number')}
            <label className="block space-y-1 text-sm">
              <span className="text-muted-foreground">{t('promoBatch.type')}</span>
              <select className={FIELD} value={form.discount_type} onChange={set('discount_type')}>
                <option value="percent">{t('promoBatch.percent')}</option>
                <option value="fixed">{t('promoBatch.fixed')}</option>
              </select>
            </label>
            {field('discount_value', t('promoBatch.value'), 'number')}
            {field('min_order_amount', t('promoBatch.minOrder'), 'number')}
            {field('max_uses', t('promoBatch.maxUses'), 'number')}
            {field('per_user_limit', t('promoBatch.perUser'), 'number')}
            {field('days', t('promoBatch.days'), 'number')}
          </section>

          <div className="flex flex-wrap gap-3">
            <Button variant="outline" onClick={preview} disabled={busy}>{t('promoBatch.preview')}</Button>
            <Button onClick={generate} disabled={busy}>{t('promoBatch.generate')}</Button>
          </div>

          {impact && (
            <dl className="grid max-w-xl grid-cols-2 gap-2 rounded-md border border-border p-4 text-sm" data-testid="impact">
              <dt>{t('promoBatch.orders')}</dt><dd>{impact.eligible_orders}</dd>
              <dt>{t('promoBatch.revenue')}</dt><dd>{money(impact.revenue)}</dd>
              <dt>{t('promoBatch.discount')}</dt><dd>{money(impact.discount)}</dd>
              <dt>{t('promoBatch.after')}</dt><dd>{money(impact.revenue_after)}</dd>
              <dd className="col-span-2 text-muted-foreground">{t('promoBatch.estimate')}</dd>
            </dl>
          )}

          {codes.length > 0 && (
            <section className="space-y-2">
              <Button variant="outline" onClick={copyAll}>{t('promoBatch.copy')}</Button>
              <ul className="grid gap-1 font-mono text-sm sm:grid-cols-2 lg:grid-cols-3" dir="ltr" data-testid="codes">
                {codes.map((c) => <li key={c}>{c}</li>)}
              </ul>
            </section>
          )}
        </>
      )}
    </div>
  );
}
