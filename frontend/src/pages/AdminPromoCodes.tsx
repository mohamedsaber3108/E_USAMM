import { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import SEO from '@/components/SEO';
import { Button } from '@/components/ui/button';
import adminApi, { type PromoCodeRow, type PromoImpact } from '@/api/admin';
import { fmtNumber } from '@/lib/formatAdmin';
import { Bdi } from '@/components/ui/Bdi';

/**
 * Promo batch tools (P07-S2-T11). The server decides everything: it answers 404
 * while PROMO_BATCH_TOOLS_ENABLED is off and 403 without the pricing permission.
 * The impact numbers are the server's integer minor units, shown through its display strings.
 */

type Status = 'ok' | 'off' | 'forbidden';

const FIELD = 'w-full rounded-md border border-border bg-background px-3 py-2 text-sm';

export default function AdminPromoCodes() {
  const { t, i18n } = useTranslation();
  const ar = !!i18n.language?.startsWith('ar');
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

  // ── Single codes (P24-A4-T2/T3). The server validates; amounts are typed by staff. ──
  const EMPTY_ONE = {
    code: '', discount_type: 'percent', discount_value: '', min_order_amount: '0',
    max_uses: '1', per_user_limit: '1', scope_item_type: '', scope_item_ids: '',
    starts_at: '', expires_at: '', first_purchase_only: false, hidden: false,
  };
  const [one, setOne] = useState(EMPTY_ONE);
  // The form is also the edit screen: create, edit one code, or duplicate one (copy starts inactive).
  const [mode, setMode] = useState<{ kind: 'create' | 'edit' | 'duplicate'; row?: PromoCodeRow }>({ kind: 'create' });
  const [rows, setRows] = useState<PromoCodeRow[]>([]);
  const [showHidden, setShowHidden] = useState(false);
  const [showDeleted, setShowDeleted] = useState(false);

  const setOneField = (key: keyof typeof one) => (e: { target: { value: string } }) =>
    setOne((f) => ({ ...f, [key]: e.target.value }));

  const load = useCallback(async () => {
    try {
      const res = await adminApi.promoBatch.list({
        include_hidden: showHidden ? '1' : '0', include_deleted: showDeleted ? '1' : '0',
      });
      setRows(res.data.results);
    } catch (err) { handleError(err); }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [showHidden, showDeleted]);

  useEffect(() => { void load(); }, [load]);

  // ISO from the server <-> the value of a datetime-local input (browser time zone).
  const toLocalInput = (iso: string | null) => {
    if (!iso) return '';
    const d = new Date(iso);
    const p = (n: number) => String(n).padStart(2, '0');
    return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`;
  };
  const fromLocalInput = (v: string) => (v ? new Date(v).toISOString() : null);

  const body = () => {
    const ids = one.scope_item_ids.split(',').map((s) => s.trim()).filter(Boolean).map(Number);
    return {
      discount_type: one.discount_type, discount_value: one.discount_value,
      min_order_amount: one.min_order_amount,
      max_uses: one.max_uses === '' ? null : Number(one.max_uses),
      per_user_limit: Number(one.per_user_limit),
      starts_at: fromLocalInput(one.starts_at), expires_at: fromLocalInput(one.expires_at),
      scope_item_type: one.scope_item_type, scope_item_ids: one.scope_item_type ? ids : [],
      first_purchase_only: one.first_purchase_only, hidden: one.hidden,
    };
  };

  const startForm = (kind: 'edit' | 'duplicate', row: PromoCodeRow) => {
    setMode({ kind, row });
    setOne({
      code: kind === 'edit' ? row.code : `${row.code}-2`,
      discount_type: row.discount_type, discount_value: row.discount_value,
      min_order_amount: row.min_order_amount, max_uses: row.max_uses == null ? '' : String(row.max_uses),
      per_user_limit: String(row.per_user_limit), scope_item_type: row.scope_item_type,
      scope_item_ids: row.scope_item_ids.join(','), starts_at: toLocalInput(row.starts_at),
      expires_at: toLocalInput(row.expires_at), first_purchase_only: row.first_purchase_only, hidden: row.hidden,
    });
  };

  const resetForm = () => { setMode({ kind: 'create' }); setOne(EMPTY_ONE); };

  const makeOne = async () => {
    setBusy(true);
    try {
      if (mode.kind === 'edit' && mode.row) await adminApi.promoBatch.update(mode.row.id, body());
      else if (mode.kind === 'duplicate' && mode.row) await adminApi.promoBatch.action(mode.row.id, 'duplicate', { code: one.code, ...body() });
      else await adminApi.promoBatch.createOne({ code: one.code, ...body() });
      toast.success(t('promoBatch.saved'));
      resetForm();
      await load();
    } catch (err) { handleError(err); } finally { setBusy(false); }
  };

  const act = async (row: PromoCodeRow, what: 'disable' | 'enable' | 'restore' | 'delete') => {
    setBusy(true);
    try {
      if (what === 'delete') await adminApi.promoBatch.remove(row.id);
      else await adminApi.promoBatch.action(row.id, what);
      await load();
    } catch (err) { handleError(err); } finally { setBusy(false); }
  };

  // Static map: no run-time t() key. An unknown scope type shows raw.
  const scopeName = (type: string) => {
    if (type === 'course') return t('promoBatch.scope_course');
    if (type === 'bundle') return t('promoBatch.scope_bundle');
    if (type === 'bundle_v2') return t('promoBatch.scope_bundle_v2');
    return type;
  };
  const scopeLabel = (r: PromoCodeRow) =>
    r.scope_item_type && r.scope_item_ids.length
      ? `${scopeName(r.scope_item_type)} #${r.scope_item_ids.join(',')}`
      : t('promoBatch.scopeAny');
  const when = (iso: string | null) => (iso ? <Bdi>{new Date(iso).toLocaleString(ar ? 'ar-EG' : 'en-GB')}</Bdi> : t('promoBatch.never'));
  const num = (n: number) => fmtNumber(n, i18n.language, { useGrouping: false });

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
              <dt>{t('promoBatch.orders')}</dt><dd>{num(impact.eligible_orders)}</dd>
              <dt>{t('promoBatch.revenue')}</dt><dd><Bdi>{money(impact.revenue)}</Bdi></dd>
              <dt>{t('promoBatch.discount')}</dt><dd><Bdi>{money(impact.discount)}</Bdi></dd>
              <dt>{t('promoBatch.after')}</dt><dd><Bdi>{money(impact.revenue_after)}</Bdi></dd>
              <dd className="col-span-2 text-muted-foreground">{t('promoBatch.estimate')}</dd>
            </dl>
          )}

          <section className="space-y-4" aria-label={t('promoBatch.oneTitle')}>
            <h2 className="text-lg font-semibold">
              {mode.kind === 'edit' ? t('promoBatch.editTitle', { code: mode.row?.code })
                : mode.kind === 'duplicate' ? t('promoBatch.duplicateTitle', { code: mode.row?.code })
                : t('promoBatch.oneTitle')}
            </h2>
            {mode.kind === 'duplicate' && <p className="text-sm text-muted-foreground">{t('promoBatch.duplicateNote')}</p>}
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <label className="block space-y-1 text-sm">
                <span className="text-muted-foreground">{t('promoBatch.code')}</span>
                <input className={FIELD} value={one.code} onChange={setOneField('code')} dir="ltr" data-testid="one-code"
                  disabled={mode.kind === 'edit'} />
              </label>
              <label className="block space-y-1 text-sm">
                <span className="text-muted-foreground">{t('promoBatch.startsAt')}</span>
                <input className={FIELD} type="datetime-local" value={one.starts_at} onChange={setOneField('starts_at')} dir="ltr" data-testid="one-starts" />
              </label>
              <label className="block space-y-1 text-sm">
                <span className="text-muted-foreground">{t('promoBatch.expiresAt')}</span>
                <input className={FIELD} type="datetime-local" value={one.expires_at} onChange={setOneField('expires_at')} dir="ltr" data-testid="one-expires" />
              </label>
              <label className="block space-y-1 text-sm">
                <span className="text-muted-foreground">{t('promoBatch.type')}</span>
                <select className={FIELD} value={one.discount_type} onChange={setOneField('discount_type')}>
                  <option value="percent">{t('promoBatch.percent')}</option>
                  <option value="fixed">{t('promoBatch.fixed')}</option>
                </select>
              </label>
              <label className="block space-y-1 text-sm">
                <span className="text-muted-foreground">{t('promoBatch.value')}</span>
                <input className={FIELD} type="number" value={one.discount_value} onChange={setOneField('discount_value')} dir="ltr" data-testid="one-value" />
              </label>
              <label className="block space-y-1 text-sm">
                <span className="text-muted-foreground">{t('promoBatch.minOrder')}</span>
                <input className={FIELD} type="number" value={one.min_order_amount} onChange={setOneField('min_order_amount')} dir="ltr" />
              </label>
              <label className="block space-y-1 text-sm">
                <span className="text-muted-foreground">{t('promoBatch.maxUses')}</span>
                <input className={FIELD} type="number" value={one.max_uses} onChange={setOneField('max_uses')} dir="ltr" />
              </label>
              <label className="block space-y-1 text-sm">
                <span className="text-muted-foreground">{t('promoBatch.perUser')}</span>
                <input className={FIELD} type="number" value={one.per_user_limit} onChange={setOneField('per_user_limit')} dir="ltr" />
              </label>
              <label className="block space-y-1 text-sm">
                <span className="text-muted-foreground">{t('promoBatch.scopeType')}</span>
                <select className={FIELD} value={one.scope_item_type} onChange={setOneField('scope_item_type')}>
                  <option value="">{t('promoBatch.scopeAny')}</option>
                  <option value="course">{t('promoBatch.scopeCourse')}</option>
                  <option value="bundle">{t('promoBatch.scopeBundle')}</option>
                  <option value="bundle_v2">{t('promoBatch.scopeBundleV2')}</option>
                </select>
              </label>
              {one.scope_item_type && (
                <label className="block space-y-1 text-sm">
                  <span className="text-muted-foreground">{t('promoBatch.scopeIds')}</span>
                  <input className={FIELD} value={one.scope_item_ids} onChange={setOneField('scope_item_ids')} dir="ltr" />
                </label>
              )}
            </div>
            <div className="flex flex-wrap gap-4 text-sm">
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={one.first_purchase_only}
                  onChange={(e) => setOne((f) => ({ ...f, first_purchase_only: e.target.checked }))} />
                {t('promoBatch.firstOnly')}
              </label>
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={one.hidden}
                  onChange={(e) => setOne((f) => ({ ...f, hidden: e.target.checked }))} />
                {t('promoBatch.hidden')}
              </label>
            </div>
            <div className="flex gap-3">
              <Button onClick={makeOne} disabled={busy}>
                {mode.kind === 'create' ? t('promoBatch.makeOne') : t('promoBatch.save')}
              </Button>
              {mode.kind !== 'create' && (
                <Button variant="outline" onClick={resetForm} disabled={busy}>{t('promoBatch.cancel')}</Button>
              )}
            </div>
          </section>

          <section className="space-y-3" aria-label={t('promoBatch.listTitle')}>
            <h2 className="text-lg font-semibold">{t('promoBatch.listTitle')}</h2>
            <div className="flex flex-wrap gap-4 text-sm">
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={showHidden} onChange={(e) => setShowHidden(e.target.checked)} />
                {t('promoBatch.showHidden')}
              </label>
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={showDeleted} onChange={(e) => setShowDeleted(e.target.checked)} />
                {t('promoBatch.showDeleted')}
              </label>
            </div>
            {rows.length === 0 ? (
              <p className="text-sm text-muted-foreground">{t('promoBatch.empty')}</p>
            ) : (
              <ul className="divide-y divide-border rounded-md border border-border" data-testid="code-rows">
                {rows.map((r) => (
                  <li key={r.id} className="flex flex-wrap items-center justify-between gap-2 p-3 text-sm">
                    <span>
                      <span className="font-mono" dir="ltr">{r.code}</span>{' '}
                      <span dir="ltr">{r.discount_type === 'percent' ? `${r.discount_value}%` : r.discount_value}</span>{' · '}
                      <Bdi dir="ltr">{num(r.uses_count)}{r.max_uses != null ? `/${num(r.max_uses)}` : ''}</Bdi> {t('promoBatch.used')}{' · '}
                      {r.deleted_at ? t('promoBatch.statusDeleted') : r.is_active ? t('promoBatch.statusActive') : t('promoBatch.statusDisabled')}
                      <span className="block text-muted-foreground">
                        {t('promoBatch.expiresAt')}: {when(r.expires_at)}{' · '}{t('promoBatch.scopeType')}: {scopeLabel(r)}
                      </span>
                    </span>
                    <span className="flex gap-2">
                      {r.deleted_at ? (
                        <Button size="sm" variant="outline" disabled={busy} onClick={() => act(r, 'restore')}>{t('promoBatch.restore')}</Button>
                      ) : (
                        <>
                          <Button size="sm" variant="outline" disabled={busy} onClick={() => act(r, r.is_active ? 'disable' : 'enable')}>
                            {r.is_active ? t('promoBatch.disable') : t('promoBatch.enable')}
                          </Button>
                          <Button size="sm" variant="outline" disabled={busy} onClick={() => startForm('edit', r)}>{t('promoBatch.edit')}</Button>
                          <Button size="sm" variant="outline" disabled={busy} onClick={() => startForm('duplicate', r)}>{t('promoBatch.duplicate')}</Button>
                          <Button size="sm" variant="outline" disabled={busy} onClick={() => act(r, 'delete')}>{t('promoBatch.delete')}</Button>
                        </>
                      )}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </section>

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
