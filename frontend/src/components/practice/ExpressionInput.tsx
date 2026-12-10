import { useTranslation } from 'react-i18next';

interface Props {
  variables: string[];
  value: string;
  disabled?: boolean;
  onChange: (value: string) => void;
}

/** Algebra drill: one line, left to right. Names the letters the answer may use. */
export default function ExpressionInput({ variables, value, disabled, onChange }: Props) {
  const { t } = useTranslation();
  return (
    <label className="flex flex-col gap-1 text-sm font-medium text-foreground">
      {t('practice.drill.expressionLabel')}
      <input
        type="text"
        dir="ltr"
        spellCheck={false}
        autoComplete="off"
        autoCapitalize="off"
        value={value}
        disabled={disabled}
        maxLength={300}
        onChange={(e) => onChange(e.target.value)}
        className="rounded-lg border border-border bg-background px-3 py-2 font-mono text-sm focus:outline-none focus:ring-2 focus:ring-primary"
        data-testid="drill-expression"
      />
      <span className="text-xs font-normal text-muted-foreground">
        {t('practice.drill.expressionHelp')} {variables.length > 0 && <bdi dir="ltr">{variables.join(', ')}</bdi>}
      </span>
    </label>
  );
}
