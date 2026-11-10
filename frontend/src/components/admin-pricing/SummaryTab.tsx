import { useTranslation } from 'react-i18next';
import { AlertTriangle, CheckCircle2 } from 'lucide-react';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import type { AdminPricingSummary } from '@/api/admin';
import { formatMoney, toMinor } from '@/lib/money';

interface Props {
  summary: AdminPricingSummary | null;
  lang: string;
  onShowInvalid: () => void;
}

export function SummaryTab({ summary, lang, onShowInvalid }: Props) {
  const { t } = useTranslation();
  if (!summary) return <p className="text-sm text-muted-foreground">{t('adminPricing.loading', 'Loading…')}</p>;

  const egp = (n: number | null) =>
    n === null ? '—' : formatMoney(toMinor(n), 'EGP', lang, { wholeIfInteger: true });
  const maxCount = Math.max(1, ...summary.distribution.map((d) => d.count));

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader><CardTitle className="text-base">{t('adminPricing.distribution', 'Price distribution')}</CardTitle></CardHeader>
        <CardContent className="space-y-2">
          {summary.distribution.map((d) => (
            <div key={d.price} className="flex items-center gap-3 text-sm">
              <span className="w-24 shrink-0 font-medium">{egp(d.price)}</span>
              <div className="h-3 flex-1 rounded bg-muted overflow-hidden" aria-hidden="true">
                <div className="h-full rounded bg-primary" style={{ width: `${(d.count / maxCount) * 100}%` }} />
              </div>
              <span className="w-24 shrink-0 text-end text-muted-foreground">{d.count} · {d.percent}%</span>
            </div>
          ))}
          <p className="pt-2 text-xs text-muted-foreground">
            {t('adminPricing.stats', 'Average {{avg}} · lowest {{min}} · highest {{max}}', {
              avg: egp(summary.average_price), min: egp(summary.min_price), max: egp(summary.max_price),
            })}
          </p>
        </CardContent>
      </Card>

      <Card>
        <CardHeader><CardTitle className="text-base">{t('adminPricing.byCategory', 'By category')}</CardTitle></CardHeader>
        <CardContent className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-start text-muted-foreground border-b border-border">
                <th className="py-2 pe-3 text-start font-medium">{t('adminPricing.category', 'Category')}</th>
                <th className="py-2 px-3 text-start font-medium">{t('adminPricing.kpiTotal', 'Courses')}</th>
                <th className="py-2 px-3 text-start font-medium">{t('adminPricing.kpiPaid', 'Paid (valid)')}</th>
                <th className="py-2 px-3 text-start font-medium">{t('adminPricing.kpiFree', 'Free')}</th>
                <th className="py-2 px-3 text-start font-medium">{t('adminPricing.range', 'Range')}</th>
                <th className="py-2 ps-3 text-start font-medium">{t('adminPricing.avg', 'Average')}</th>
              </tr>
            </thead>
            <tbody>
              {summary.by_category.map((c) => (
                <tr key={c.category_id} className="border-b border-border/50">
                  <td className="py-2 pe-3">{c.category_name}</td>
                  <td className="py-2 px-3">{c.courses}</td>
                  <td className="py-2 px-3">{c.paid}</td>
                  <td className="py-2 px-3">{c.free}</td>
                  <td className="py-2 px-3">{c.min_price === null ? '—' : `${egp(c.min_price)} – ${egp(c.max_price)}`}</td>
                  <td className="py-2 ps-3">{c.avg_price === null ? '—' : egp(Math.round(c.avg_price))}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            {summary.invalid_count > 0
              ? <AlertTriangle className="h-4 w-4 text-destructive" aria-hidden="true" />
              : <CheckCircle2 className="h-4 w-4 text-success" aria-hidden="true" />}
            {t('adminPricing.attention', 'Missing, invalid or outdated prices')}
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          {summary.invalid_count === 0 ? (
            <p className="text-sm text-muted-foreground">{t('adminPricing.allValid', 'Every course price follows the pricing rules.')}</p>
          ) : (
            <>
              <div className="flex flex-wrap gap-2">
                {Object.entries(summary.invalid_by_issue).map(([code, n]) => (
                  <Badge key={code} variant="secondary">{t(`adminPricing.issue.${code}`, code.replace(/_/g, ' '))}: {n}</Badge>
                ))}
              </div>
              <ul className="divide-y divide-border/50 text-sm">
                {summary.invalid.slice(0, 20).map((r) => (
                  <li key={r.id} className="py-2 flex flex-wrap items-center justify-between gap-2">
                    <span className="font-medium">{r.title}</span>
                    <span className="text-muted-foreground">
                      {r.pricing_type} · {r.price} {r.currency} — {r.issues.map((i) => i.message).join(' ')}
                    </span>
                  </li>
                ))}
              </ul>
              <Button size="sm" onClick={onShowInvalid}>{t('adminPricing.fixThem', 'Show them in the Courses tab')}</Button>
            </>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
