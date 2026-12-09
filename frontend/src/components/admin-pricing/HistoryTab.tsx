import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import adminApi, { type AdminPriceChange } from '@/api/admin';
import { formatMoney, toMinor } from '@/lib/money';

interface Props {
  lang: string;
  /** Changes whenever the price list reloads, so a fresh save shows up here. */
  version?: unknown;
}

/** Price change history: who changed which price, from what to what, when and why. */
export function HistoryTab({ lang, version }: Props) {
  const { t } = useTranslation();
  const [rows, setRows] = useState<AdminPriceChange[] | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let cancelled = false;
    adminApi.pricing.priceChanges({ limit: 100 })
      .then((res) => { if (!cancelled) { setRows(res.data.results); setFailed(false); } })
      .catch(() => { if (!cancelled) setFailed(true); });
    return () => { cancelled = true; };
  }, [version]);

  const egp = (v: string | null) =>
    v === null ? '—' : formatMoney(toMinor(Number(v)), 'EGP', lang, { wholeIfInteger: true });

  if (failed) return <p role="alert" className="text-sm text-destructive">{t('adminPricing.historyFailed', 'Could not load the price history.')}</p>;
  if (!rows) return <p className="text-sm text-muted-foreground">{t('adminPricing.loading', 'Loading…')}</p>;

  return (
    <div className="overflow-x-auto rounded-xl border border-border">
      <table className="w-full text-sm">
        <thead className="bg-muted/40 text-muted-foreground">
          <tr>
            <th className="p-3 text-start font-medium">{t('adminPricing.historyWhen', 'When')}</th>
            <th className="p-3 text-start font-medium">{t('adminPricing.historyItem', 'Item')}</th>
            <th className="p-3 text-start font-medium">{t('adminPricing.historyOld', 'Old price')}</th>
            <th className="p-3 text-start font-medium">{t('adminPricing.historyNew', 'New price')}</th>
            <th className="p-3 text-start font-medium">{t('adminPricing.historyBy', 'Changed by')}</th>
            <th className="p-3 text-start font-medium">{t('adminPricing.historyReason', 'Reason')}</th>
          </tr>
        </thead>
        <tbody>
          {rows.length === 0 && (
            <tr><td colSpan={6} className="p-6 text-center text-muted-foreground">
              {t('adminPricing.historyEmpty', 'No price changes yet.')}
            </td></tr>
          )}
          {rows.map((r) => (
            <tr key={r.id} className="border-t border-border/50">
              <td className="p-3 whitespace-nowrap">{new Date(r.at).toLocaleString(lang)}</td>
              <td className="p-3">
                <div className="font-medium text-foreground">{r.item_label || `#${r.item_id}`}</div>
                <div className="text-xs text-muted-foreground">{r.item_type}</div>
              </td>
              <td className="p-3">{egp(r.old_price)}</td>
              <td className="p-3">{egp(r.new_price)}</td>
              <td className="p-3 text-muted-foreground">{r.actor ?? '—'}</td>
              <td className="p-3 text-muted-foreground">{r.reason || '—'}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
