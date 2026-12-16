import { useCallback, useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import { AlertTriangle, CheckCircle2, Coins, Layers, RefreshCcw, Tags } from 'lucide-react';
import SEO from '@/components/SEO';
import { Button } from '@/components/ui/button';
import adminApi, {
  type AdminPricingCourse,
  type AdminPricingCourseList,
  type AdminPricingRates,
  type AdminPricingSummary,
  type PricedItemType,
} from '@/api/admin';
import { formatMoney, toMinor } from '@/lib/money';
import { DEFAULT_PRICE_POINTS, explainFreeFormPriceError, explainPriceError } from '@/lib/pricing';
import { HistoryTab } from '@/components/admin-pricing/HistoryTab';
import { CoursesTab } from '@/components/admin-pricing/CoursesTab';
import { SummaryTab } from '@/components/admin-pricing/SummaryTab';
import { RatesTab } from '@/components/admin-pricing/RatesTab';
import { EMPTY_FILTERS, Kpi, errorMessage, type Filters } from '@/components/admin-pricing/shared';

/**
 * Admin Pricing Control.
 *
 * EGP base price of every course, editable ONLY through the approved price points;
 * derived prices in other currencies (display-only); exchange-rate settings; bulk
 * updates; filters; distribution summary; list of invalid/outdated prices.
 *
 * Validation is enforced twice: this UI only offers/accepts approved prices (fast
 * feedback) and the SERVER re-validates every write (the real guarantee). Server
 * errors are always surfaced. Price writes need `pricing_edit`, rate writes need
 * `currency_manage`; a 403 is shown honestly.
 */

type Tab = 'courses' | 'summary' | 'rates' | 'history';

export default function AdminPricing() {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;

  const [tab, setTab] = useState<Tab>('courses');
  const [points, setPoints] = useState<number[]>([...DEFAULT_PRICE_POINTS]);
  const [filters, setFilters] = useState<Filters>(EMPTY_FILTERS);
  const [page, setPage] = useState(1);
  const [list, setList] = useState<AdminPricingCourseList | null>(null);
  const [summary, setSummary] = useState<AdminPricingSummary | null>(null);
  const [rates, setRates] = useState<AdminPricingRates | null>(null);
  const [selected, setSelected] = useState<Set<number>>(new Set());
  const [bulkPrice, setBulkPrice] = useState('');
  const [busy, setBusy] = useState<number | string | null>(null);
  const [loading, setLoading] = useState(true);
  const [forbidden, setForbidden] = useState(false);
  const [rateDraft, setRateDraft] = useState<Record<string, { rate: string; note: string }>>({});

  const loadList = useCallback(async () => {
    try {
      const params: Record<string, string | number> = { page, page_size: 100, ordering: filters.ordering };
      (['search', 'category', 'status', 'validity', 'price'] as const).forEach((k) => {
        if (filters[k]) params[k] = filters[k];
      });
      const res = await adminApi.pricing.courses(params);
      setList(res.data);
      if (res.data.approved_price_points?.length) setPoints(res.data.approved_price_points);
      setForbidden(false);
    } catch (err: any) {
      if (err?.response?.status === 403) setForbidden(true);
      else toast.error(errorMessage(err, t('adminPricing.loadFailed', 'Could not load course prices.')));
    }
  }, [filters, page, t]);

  const loadSummary = useCallback(async () => {
    try { setSummary((await adminApi.pricing.summary()).data); } catch { /* list call reports errors */ }
  }, []);

  const loadRates = useCallback(async () => {
    try { setRates((await adminApi.pricing.rates()).data); } catch { /* list call reports errors */ }
  }, []);

  const refreshAll = useCallback(async () => {
    setLoading(true);
    await Promise.all([loadList(), loadSummary(), loadRates()]);
    setLoading(false);
  }, [loadList, loadSummary, loadRates]);

  useEffect(() => { refreshAll(); /* eslint-disable-next-line react-hooks/exhaustive-deps */ }, [filters, page]);

  const setFilter = (key: keyof Filters, value: string) => {
    setPage(1);
    setSelected(new Set());
    setFilters((f) => ({ ...f, [key]: value }));
  };

  // ── single update ─────────────────────────────────────────────────────────
  const save = async (id: number, data: { price?: number; pricing_type?: string }) => {
    setBusy(id);
    try {
      await adminApi.pricing.updateCourse(id, data);
      toast.success(t('adminPricing.saved', 'Price saved.'));
      await refreshAll();
    } catch (err: any) {
      toast.error(errorMessage(err, t('adminPricing.saveFailed', 'Could not save the price.')));
      await loadList();   // put the control back to the stored value
    } finally {
      setBusy(null);
    }
  };

  const freeForm = rates?.enforce_price_points === false;

  const changePrice = async (row: AdminPricingCourse, value: string) => {
    if (value === '') return;
    if (value === 'free' || (freeForm && value.trim() === '0')) {
      if (!window.confirm(t('adminPricing.confirmFree', 'Make "{{title}}" free?', { title: row.title }))) return;
      await save(row.id, { pricing_type: 'free' });
      return;
    }
    const n = Number(value);
    // Free-form unless the enforce switch is ON (until the settings load: assume ON, the safe side).
    const problem = freeForm ? explainFreeFormPriceError(n) : explainPriceError(n, points);   // fast feedback; the server re-validates
    if (problem) { toast.error(problem); return; }
    await save(row.id, { price: n, pricing_type: row.pricing_type === 'both' ? 'both' : 'one_time' });
  };

  // ── bulk update ───────────────────────────────────────────────────────────
  const toggleRow = (id: number) =>
    setSelected((s) => { const n = new Set(s); if (n.has(id)) n.delete(id); else n.add(id); return n; });

  const rows = list?.results ?? [];
  const allSelected = rows.length > 0 && rows.every((r) => selected.has(r.id));
  const toggleAll = () => setSelected(allSelected ? new Set() : new Set(rows.map((r) => r.id)));

  const applyBulk = async () => {
    if (!selected.size || !bulkPrice) return;
    const isFree = bulkPrice === 'free';
    if (!isFree) {
      const problem = freeForm ? explainFreeFormPriceError(Number(bulkPrice)) : explainPriceError(Number(bulkPrice), points);
      if (problem) { toast.error(problem); return; }
    }
    const label = isFree
      ? t('adminPricing.free', 'Free')
      : formatMoney(toMinor(Number(bulkPrice)), 'EGP', lang, { wholeIfInteger: true });
    if (!window.confirm(t('adminPricing.confirmBulk', 'Set {{count}} course(s) to {{price}}?', { count: selected.size, price: label }))) return;
    setBusy('bulk');
    try {
      const res = await adminApi.pricing.bulkUpdate({
        course_ids: [...selected],
        ...(isFree ? { pricing_type: 'free' } : { price: Number(bulkPrice), pricing_type: 'one_time' }),
      });
      toast.success(t('adminPricing.bulkApplied', '{{count}} course(s) updated.', { count: res.data.updated_count }));
      setSelected(new Set());
      setBulkPrice('');
      await refreshAll();
    } catch (err: any) {
      toast.error(errorMessage(err, t('adminPricing.saveFailed', 'Could not save the price.')));
    } finally {
      setBusy(null);
    }
  };

  // ── exchange rates ────────────────────────────────────────────────────────
  const saveRate = async (currency: string) => {
    const draft = rateDraft[currency];
    if (!draft?.rate) return;
    setBusy(`rate-${currency}`);
    try {
      await adminApi.pricing.setRate(currency, draft.rate.trim(), draft.note?.trim() || undefined);
      toast.success(t('adminPricing.rateSaved', '{{currency}} rate saved. Derived prices were recalculated.', { currency }));
      setRateDraft((d) => ({ ...d, [currency]: { rate: '', note: '' } }));
      await refreshAll();
    } catch (err: any) {
      toast.error(errorMessage(err, t('adminPricing.rateFailed', 'Could not save the exchange rate.')));
    } finally {
      setBusy(null);
    }
  };

  // ── fixed USD surcharge + live rate sync ──────────────────────────────────
  const saveSurcharge = async (value: string) => {
    if (!window.confirm(t('adminPricing.confirmSurcharge', 'Set the USD surcharge to {{value}} for every course and currency?', { value }))) return;
    setBusy('surcharge');
    try {
      await adminApi.pricing.setSurcharge(value);
      toast.success(t('adminPricing.surchargeSaved', 'Surcharge saved. All converted prices were recalculated.'));
      await refreshAll();
    } catch (err) {
      toast.error(errorMessage(err, t('adminPricing.surchargeFailed', 'Could not save the surcharge.')));
    } finally {
      setBusy(null);
    }
  };

  // ── enforce switch, promo-field switch and per-item override ──────────────
  const saveSwitch = async (data: { enforce_price_points?: boolean; promo_field_visible?: boolean }) => {
    setBusy('switch');
    try {
      const res = await adminApi.pricing.setSwitches(data);
      setRates(res.data);
      toast.success(t('adminPricing.switchSaved', 'Setting saved.'));
      await loadList();
    } catch (err) {
      toast.error(errorMessage(err, t('adminPricing.switchFailed', 'Could not save the setting.')));
    } finally {
      setBusy(null);
    }
  };

  const saveOverride = async (item_type: PricedItemType, item_id: number, visible: boolean | null) => {
    setBusy('override');
    try {
      const res = await adminApi.pricing.setPromoFieldOverride({ item_type, item_id, visible });
      setRates(res.data);
      toast.success(t('adminPricing.switchSaved', 'Setting saved.'));
    } catch (err) {
      toast.error(errorMessage(err, t('adminPricing.switchFailed', 'Could not save the setting.')));
    } finally {
      setBusy(null);
    }
  };

  const syncRates = async () => {
    setBusy('sync');
    try {
      const res = await adminApi.pricing.syncRates();
      const n = Object.keys(res.data.sync?.updated ?? {}).length;
      toast.success(t('adminPricing.syncDone', 'Rates updated ({{count}} changed).', { count: n }));
      await refreshAll();
    } catch (err) {
      toast.error(errorMessage(err, t('adminPricing.syncFailed', 'Could not update the rates.')));
    } finally {
      setBusy(null);
    }
  };

  const quoteCurrencies = useMemo(() => (rates?.rates ?? []).map((r) => r.currency), [rates]);
  const categories = summary?.by_category ?? [];

  if (forbidden) {
    return (
      <div className="container mx-auto px-6 py-16 text-center">
        <p className="text-muted-foreground">{t('adminPricing.forbidden', 'You do not have permission to view course pricing.')}</p>
      </div>
    );
  }

  const tabLabel: Record<Tab, string> = {
    courses: t('adminPricing.tab.courses', 'Courses'),
    summary: t('adminPricing.tab.summary', 'Summary'),
    rates: t('adminPricing.tab.rates', 'Exchange rates'),
    history: t('adminPricing.tab.history', 'Price history'),
  };

  return (
    <div className="min-h-screen" dir={lang?.startsWith('ar') ? 'rtl' : 'ltr'}>
      <SEO title={t('adminPricing.title', 'Course Pricing')} description="" url="/admin/pricing" />
      <div className="container mx-auto px-4 md:px-8 py-8 space-y-6">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold text-foreground">{t('adminPricing.title', 'Course Pricing')}</h1>
            <p className="text-sm text-muted-foreground mt-1">
              {t('adminPricing.subtitle', 'EGP is the base price. Other currencies are calculated automatically from the exchange rates and are display-only.')}
            </p>
          </div>
          <Button variant="outline" size="sm" onClick={refreshAll} disabled={loading} className="gap-2">
            <RefreshCcw className="h-4 w-4" aria-hidden="true" /> {t('adminPricing.refresh', 'Refresh')}
          </Button>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <Kpi icon={Layers} label={t('adminPricing.kpiTotal', 'Courses')} value={summary?.total} />
          <Kpi icon={Tags} label={t('adminPricing.kpiPaid', 'Paid (valid)')} value={summary?.paid_valid} />
          <Kpi icon={Coins} label={t('adminPricing.kpiFree', 'Free')} value={summary?.free} />
          <Kpi
            icon={summary && summary.invalid_count > 0 ? AlertTriangle : CheckCircle2}
            label={t('adminPricing.kpiInvalid', 'Need attention')}
            value={summary?.invalid_count}
            tone={summary && summary.invalid_count > 0 ? 'bad' : 'good'}
          />
        </div>

        <div role="tablist" className="flex gap-1 border-b border-border">
          {(['courses', 'summary', 'rates', 'history'] as const).map((k) => (
            <button
              key={k}
              role="tab"
              aria-selected={tab === k}
              onClick={() => setTab(k)}
              className={`px-4 py-2 text-sm font-medium border-b-2 -mb-px transition-colors ${
                tab === k ? 'border-primary text-primary' : 'border-transparent text-muted-foreground hover:text-foreground'
              }`}
            >
              {tabLabel[k]}
            </button>
          ))}
        </div>

        {tab === 'courses' && (
          <CoursesTab
            list={list} points={points} filters={filters} setFilter={setFilter} categories={categories}
            selected={selected} toggleRow={toggleRow} toggleAll={toggleAll}
            onChangePrice={changePrice} busy={busy}
            bulkPrice={bulkPrice} setBulkPrice={setBulkPrice} onApplyBulk={applyBulk}
            quoteCurrencies={quoteCurrencies} lang={lang} page={page} setPage={setPage} freeForm={freeForm}
          />
        )}
        {tab === 'summary' && (
          <SummaryTab
            summary={summary} lang={lang}
            onShowInvalid={() => { setFilter('validity', 'invalid'); setTab('courses'); }}
          />
        )}
        {tab === 'rates' && (
          <RatesTab
            rates={rates} draft={rateDraft} setDraft={setRateDraft} onSave={saveRate}
            onSaveSurcharge={saveSurcharge} onSync={syncRates} busy={busy} lang={lang}
            onSaveSwitch={saveSwitch} onSaveOverride={saveOverride}
          />
        )}
        {tab === 'history' && <HistoryTab lang={lang} version={list?.results} />}
      </div>
    </div>
  );
}
