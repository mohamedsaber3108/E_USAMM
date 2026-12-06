import { useTranslation } from 'react-i18next';

interface Props {
  options: { id: string; text: string }[];
  value: string[];
  disabled?: boolean;
  onChange: (ids: string[]) => void;
}

/** Many choices. Native checkboxes: Tab to move, Space to tick. */
export default function MultiSelectInput({ options, value, disabled, onChange }: Props) {
  const { t } = useTranslation();
  const toggle = (id: string) =>
    onChange(value.includes(id) ? value.filter((v) => v !== id) : [...value, id]);
  return (
    <fieldset className="space-y-2" disabled={disabled}>
      <legend className="sr-only">{t('practice.drill.pickMany')}</legend>
      {options.map((o) => (
        <label
          key={o.id}
          className="flex cursor-pointer items-start gap-3 rounded-xl border border-border bg-card p-3 text-sm has-[:checked]:border-primary has-[:checked]:bg-primary/5"
        >
          <input
            type="checkbox"
            value={o.id}
            checked={value.includes(o.id)}
            onChange={() => toggle(o.id)}
            className="mt-0.5"
          />
          <span className="text-foreground">{o.text}</span>
        </label>
      ))}
    </fieldset>
  );
}
