import { useState } from 'react';
import { AlertTriangle } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import type { AdminPricingCourse, AdminPricingCourseList } from '@/api/admin';
import { formatMoney, toMinor } from '@/lib/money';
import { formatQuote, usableQuote } from '@/lib/pricing';
import { controlClass, type Filters } from './shared';

interface Props {
  list: AdminPricingCourseList | null;
  points: number[];
  filters: Filters;
  setFilter: (key: keyof Filters, value: string) => void;
  categories: { category_id: number; category_name: string }[];
  selected: Set<number>;
  toggleRow: (id: number) => void;
  toggleAll: () => void;
  onChangePrice: (row: AdminPricingCourse, value: string) => void;
  busy: number | string | null;
  bulkPrice: string;
  setBulkPrice: (v: string) => void;
  onApplyBulk: () => void;
  quoteCurrencies: string[];
  lang: string;
  page: number;
  setPage: (p: number) => void;
  /** Enforce switch OFF: any whole EGP price; the ladder is only a suggestion. */
  freeForm?: boolean;
}

/** Free-form price box (enforce switch OFF). The ladder shows up as suggestions. */
function FreeFormPrice({ row, initial, points, busy, onSave }: {
  row: AdminPricingCourse; initial: string; points: number[]; busy: boolean; onSave: (v: string) => void;
}) {
  const { t } = useTranslation();
  const [draft, setDraft] = useState(initial);
  const listId = `price-suggestions-${row.id}`;
  return (
    <div className="flex items-center gap-2">
      <input
        className={`${controlClass} w-28`} type="number" min={0} step={1} inputMode="numeric" list={listId}
        value={draft} onChange={(e) => setDraft(e.target.value)}
        onKeyDown={(e) => { if (e.key === 'Enter' && draft !== initial && draft !== '') onSave(draft); }}
        aria-label={`${t('adminPricing.basePrice', 'Base price')}: ${row.title}`}
      />
      <datalist id={listId}>{points.map((pt) => <option key={pt} value={pt} />)}</datalist>
      <Button size="sm" variant="outline" disabled={busy || draft === '' || draft === initial} onClick={() => onSave(draft)}>
        {t('adminPricing.savePrice', 'Save')}
      </Button>
    </div>
  );
}

export function CoursesTab(p: Props) {
  const { t } = useTranslation();
  const rows = p.list?.results ?? [];
  const allSelected = rows.length > 0 && rows.every((r) => p.selected.has(r.id));
  const egp = (n: number) => formatMoney(toMinor(n), 'EGP', p.lang, { wholeIfInteger: true });
  const totalPages = p.list ? Math.max(1, Math.ceil(p.list.count / p.list.page_size)) : 1;
  const priceOptions = (
    <>
      <option value="free">{t('adminPricing.free', 'Free')}</option>
      {p.points.map((pt) => <option key={pt} value={pt}>{egp(pt)}</option>)}
    </>
  );

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap gap-2">
        <input
          className={`${controlClass} w-56`}
          placeholder={t('adminPricing.search', 'Search title or slug…')}
          aria-label={t('adminPricing.search', 'Search title or slug…')}
          value={p.filters.search}
          onChange={(e) => p.setFilter('search', e.target.value)}
        />
        <select className={controlClass} value={p.filters.category} aria-label={t('adminPricing.category', 'Category')}
          onChange={(e) => p.setFilter('category', e.target.value)}>
          <option value="">{t('adminPricing.allCategories', 'All categories')}</option>
          {p.categories.map((c) => <option key={c.category_id} value={c.category_id}>{c.category_name}</option>)}
        </select>
        <select className={controlClass} value={p.filters.price} aria-label={t('adminPricing.basePrice', 'Base price')}
          onChange={(e) => p.setFilter('price', e.target.value)}>
          <option value="">{t('adminPricing.anyPrice', 'Any price')}</option>
          {priceOptions}
        </select>
        <select className={controlClass} value={p.filters.validity} aria-label={t('adminPricing.validity', 'Validity')}
          onChange={(e) => p.setFilter('validity', e.target.value)}>
          <option value="">{t('adminPricing.anyValidity', 'All')}</option>
          <option value="valid">{t('adminPricing.onlyValid', 'Valid')}</option>
          <option value="invalid">{t('adminPricing.onlyInvalid', 'Needs attention')}</option>
        </select>
        <select className={controlClass} value={p.filters.status} aria-label={t('adminPricing.status', 'Status')}
          onChange={(e) => p.setFilter('status', e.target.value)}>
          <option value="">{t('adminPricing.anyStatus', 'Any status')}</option>
          <option value="published">{t('adminPricing.published', 'Published')}</option>
          <option value="draft">{t('adminPricing.draft', 'Draft')}</option>
          <option value="archived">{t('adminPricing.archived', 'Archived')}</option>
        </select>
        <select className={controlClass} value={p.filters.ordering} aria-label={t('adminPricing.sortBy', 'Sort by')}
          onChange={(e) => p.setFilter('ordering', e.target.value)}>
          <option value="category">{t('adminPricing.sortCategory', 'Category')}</option>
          <option value="title">{t('adminPricing.sortTitle', 'Title')}</option>
          <option value="price">{t('adminPricing.sortPriceAsc', 'Price: low to high')}</option>
          <option value="-price">{t('adminPricing.sortPriceDesc', 'Price: high to low')}</option>
          <option value="-updated">{t('adminPricing.sortUpdated', 'Recently updated')}</option>
        </select>
      </div>

      {p.selected.size > 0 && (
        <div className="flex flex-wrap items-center gap-2 rounded-lg border border-primary/30 bg-primary/5 p-3">
          <span className="text-sm font-medium">{t('adminPricing.selected', '{{count}} selected', { count: p.selected.size })}</span>
          <select className={controlClass} value={p.bulkPrice} aria-label={t('adminPricing.bulkPrice', 'Price for selected courses')}
            onChange={(e) => p.setBulkPrice(e.target.value)}>
            <option value="">{t('adminPricing.choosePrice', 'Choose price…')}</option>
            {priceOptions}
          </select>
          <Button size="sm" onClick={p.onApplyBulk} disabled={!p.bulkPrice || p.busy === 'bulk'}>
            {t('adminPricing.applyBulk', 'Apply to selected')}
          </Button>
        </div>
      )}

      <div className="overflow-x-auto rounded-xl border border-border">
        <table className="w-full text-sm">
          <thead className="bg-muted/40 text-muted-foreground">
            <tr>
              <th className="p-3 w-10">
                <input type="checkbox" checked={allSelected} onChange={p.toggleAll}
                  aria-label={t('adminPricing.selectAll', 'Select all')} />
              </th>
              <th className="p-3 text-start font-medium">{t('adminPricing.course', 'Course')}</th>
              <th className="p-3 text-start font-medium">{t('adminPricing.category', 'Category')}</th>
              <th className="p-3 text-start font-medium">{t('adminPricing.basePrice', 'Base price')} (EGP)</th>
              {p.quoteCurrencies.map((c) => <th key={c} className="p-3 text-start font-medium">{c}</th>)}
              <th className="p-3 text-start font-medium">{t('adminPricing.validity', 'Validity')}</th>
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 && (
              <tr><td colSpan={5 + p.quoteCurrencies.length} className="p-6 text-center text-muted-foreground">
                {t('adminPricing.noCourses', 'No courses match these filters.')}
              </td></tr>
            )}
            {rows.map((r) => {
              const value = r.is_free ? 'free' : r.is_valid && r.base_price_egp ? String(r.base_price_egp) : '';
              return (
                <tr key={r.id} className="border-t border-border/50 align-middle">
                  <td className="p-3">
                    <input type="checkbox" checked={p.selected.has(r.id)} onChange={() => p.toggleRow(r.id)}
                      aria-label={r.title} />
                  </td>
                  <td className="p-3">
                    <div className="font-medium text-foreground">{r.title}</div>
                    <div className="text-xs text-muted-foreground">{r.status} · {r.pricing_type}</div>
                  </td>
                  <td className="p-3 text-muted-foreground">{r.category_name}</td>
                  <td className="p-3">
                    {p.freeForm ? (
                      <FreeFormPrice
                        key={`${r.id}-${value}`}
                        row={r} initial={value === 'free' ? '0' : value} points={p.points}
                        busy={p.busy === r.id} onSave={(v) => p.onChangePrice(r, v)}
                      />
                    ) : (
                      <select className={controlClass} value={value} disabled={p.busy === r.id}
                        aria-label={`${t('adminPricing.basePrice', 'Base price')}: ${r.title}`}
                        onChange={(e) => p.onChangePrice(r, e.target.value)}>
                        {value === '' && <option value="">{t('adminPricing.choosePrice', 'Choose price…')}</option>}
                        {priceOptions}
                      </select>
                    )}
                    {(r.warnings ?? []).map((w) => (
                      <p key={w.code} className="mt-1 flex items-start gap-1 text-xs text-warning" role="status">
                        <AlertTriangle className="h-3 w-3 mt-0.5 shrink-0" aria-hidden="true" />
                        <span>{w.message}</span>
                      </p>
                    ))}
                  </td>
                  {p.quoteCurrencies.map((c) => {
                    const q = usableQuote(r.price_quotes, c);
                    return (
                      <td key={c} className="p-3 text-muted-foreground">
                        {q ? formatQuote(q, p.lang) : '—'}
                      </td>
                    );
                  })}
                  <td className="p-3">
                    {r.is_valid ? (
                      <Badge variant="secondary">{t('adminPricing.valid', 'Valid')}</Badge>
                    ) : (
                      <Badge variant="destructive" title={r.issues.map((i) => i.message).join(' ')}>
                        {t(`adminPricing.issue.${r.issues[0]?.code}`, r.issues[0]?.code?.replace(/_/g, ' ') ?? 'invalid')}
                      </Badge>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {totalPages > 1 && (
        <div className="flex items-center justify-center gap-3 text-sm">
          <Button variant="outline" size="sm" disabled={p.page <= 1} onClick={() => p.setPage(p.page - 1)}>
            {t('adminPricing.prev', 'Previous')}
          </Button>
          <span className="text-muted-foreground">{p.page} / {totalPages}</span>
          <Button variant="outline" size="sm" disabled={p.page >= totalPages} onClick={() => p.setPage(p.page + 1)}>
            {t('adminPricing.next', 'Next')}
          </Button>
        </div>
      )}
    </div>
  );
}
