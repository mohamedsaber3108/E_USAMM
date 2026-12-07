import { useTranslation } from 'react-i18next';
import type { DrillRegion } from '@/api';

interface Props {
  regions: DrillRegion[];
  value: string[];
  disabled?: boolean;
  onChange: (ids: string[]) => void;
}

/** A canvas of labelled boxes. Each box is a toggle button: Tab to move, Space to mark a flaw. */
export default function HotspotInput({ regions, value, disabled, onChange }: Props) {
  const { t } = useTranslation();
  const toggle = (id: string) => onChange(value.includes(id) ? value.filter((v) => v !== id) : [...value, id]);
  return (
    <fieldset disabled={disabled} className="space-y-2">
      <legend className="text-sm text-muted-foreground">{t('practice.drill.markFlaws')}</legend>
      <div
        dir="ltr"
        className="relative aspect-[4/3] w-full overflow-hidden rounded-xl border border-border bg-muted/20"
        data-testid="drill-hotspots"
      >
        {regions.map((r) => {
          const on = value.includes(r.id);
          return (
            <button
              key={r.id}
              type="button"
              aria-pressed={on}
              onClick={() => toggle(r.id)}
              style={{ left: `${r.x}%`, top: `${r.y}%`, width: `${r.w}%`, height: `${r.h}%` }}
              className={`absolute flex items-center justify-center overflow-hidden rounded-md border px-1 text-xs ${
                on ? 'border-destructive bg-destructive/10 text-destructive' : 'border-border bg-card text-foreground'
              }`}
            >
              {r.label}
            </button>
          );
        })}
      </div>
    </fieldset>
  );
}
