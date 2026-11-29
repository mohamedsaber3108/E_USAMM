import { useTranslation } from 'react-i18next';
import { SORT_MODES, parseSort, type SortMode } from '@/lib/listOrder';
import { useSortMode } from '@/hooks/useSortMode';

export default function SortSelect({ className = '', hide = [] }: { className?: string; hide?: SortMode[] }) {
  const { t } = useTranslation();
  const { mode, setMode } = useSortMode(hide);
  return (
    <label className={`inline-flex items-center gap-2 text-sm font-medium text-foreground ${className}`}>
      <span>{t('sort.label')}</span>
      <select
        value={mode}
        onChange={(e) => setMode(parseSort(e.target.value))}
        className="rounded-lg border border-border bg-background px-3 py-2 text-sm focus-ring"
      >
        {SORT_MODES.filter((m) => !hide.includes(m)).map((m) => (
          <option key={m} value={m}>
            {t(`sort.${m}`)}
          </option>
        ))}
      </select>
    </label>
  );
}
