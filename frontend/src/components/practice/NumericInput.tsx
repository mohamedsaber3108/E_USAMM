import { useTranslation } from 'react-i18next';

// Digits (Latin, Arabic-Indic, Persian), separators (. , Arabic decimal and thousands), signs, spaces, exponent.
// The server (parse_number) does the real parsing; this only drops letters and symbols as the learner types.
const NOT_NUMBER_CHARS = /[^0-9\u0660-\u0669\u06F0-\u06F9.,\u066B\u066C\-\u2212+\s eE]/g;

export function cleanNumberText(text: string): string {
  return text.replace(NOT_NUMBER_CHARS, '');
}

interface Props {
  value: string;
  unit: string;
  hasUnit: boolean;
  disabled?: boolean;
  onChange: (value: string, unit: string) => void;
}

export default function NumericInput({ value, unit, hasUnit, disabled, onChange }: Props) {
  const { t } = useTranslation();
  const box = 'rounded-lg border border-border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-primary';
  return (
    <div className="flex flex-wrap items-end gap-3">
      <label className="flex flex-col gap-1 text-sm font-medium text-foreground">
        {t('practice.drill.value')}
        <input
          type="text"
          inputMode="decimal"
          autoComplete="off"
          dir="auto"
          value={value}
          disabled={disabled}
          onChange={(e) => onChange(cleanNumberText(e.target.value), unit)}
          className={`${box} w-40`}
          data-testid="drill-number"
        />
      </label>
      {hasUnit && (
        <label className="flex flex-col gap-1 text-sm font-medium text-foreground">
          {t('practice.drill.unit')}
          <input
            type="text"
            autoComplete="off"
            dir="auto"
            value={unit}
            disabled={disabled}
            onChange={(e) => onChange(value, e.target.value)}
            className={`${box} w-28`}
            data-testid="drill-unit"
          />
        </label>
      )}
    </div>
  );
}
