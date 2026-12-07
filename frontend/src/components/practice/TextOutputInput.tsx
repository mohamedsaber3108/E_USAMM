import { useTranslation } from 'react-i18next';

interface Props {
  value: string;
  disabled?: boolean;
  onChange: (value: string) => void;
}

/** Code trace answer: the text the program prints. Always left to right, like code. */
export default function TextOutputInput({ value, disabled, onChange }: Props) {
  const { t } = useTranslation();
  return (
    <label className="flex flex-col gap-1 text-sm font-medium text-foreground">
      {t('practice.drill.output')}
      <textarea
        dir="ltr"
        rows={4}
        spellCheck={false}
        autoComplete="off"
        autoCapitalize="off"
        value={value}
        disabled={disabled}
        maxLength={2000}
        onChange={(e) => onChange(e.target.value)}
        className="rounded-lg border border-border bg-background px-3 py-2 font-mono text-sm focus:outline-none focus:ring-2 focus:ring-primary"
        data-testid="drill-output"
      />
      <span className="text-xs font-normal text-muted-foreground">{t('practice.drill.outputHelp')}</span>
    </label>
  );
}
