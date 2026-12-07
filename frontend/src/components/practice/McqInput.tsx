import { useId } from 'react';
import { useTranslation } from 'react-i18next';

interface Props {
  options: { id: string; text: string }[];
  value: string;
  disabled?: boolean;
  onChange: (id: string) => void;
}

/** One choice. Native radios, so arrow keys and Space work with no extra code. */
export default function McqInput({ options, value, disabled, onChange }: Props) {
  const { t } = useTranslation();
  const name = useId();
  return (
    <fieldset className="space-y-2" disabled={disabled}>
      <legend className="sr-only">{t('practice.drill.pickOne')}</legend>
      {options.map((o) => (
        <label
          key={o.id}
          className="flex cursor-pointer items-start gap-3 rounded-xl border border-border bg-card p-3 text-sm has-[:checked]:border-primary has-[:checked]:bg-primary/5"
        >
          <input
            type="radio"
            name={name}
            value={o.id}
            checked={value === o.id}
            onChange={() => onChange(o.id)}
            className="mt-0.5"
          />
          <span className="text-foreground">{o.text}</span>
        </label>
      ))}
    </fieldset>
  );
}
