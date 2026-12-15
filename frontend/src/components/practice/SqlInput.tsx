import { useTranslation } from 'react-i18next';

interface Props {
  schema: string;
  value: string;
  disabled?: boolean;
  onChange: (value: string) => void;
}

/** SQL drill: the tables the learner may query, and a box for one SELECT. Always left to right, like code. */
export default function SqlInput({ schema, value, disabled, onChange }: Props) {
  const { t } = useTranslation();
  return (
    <div className="space-y-3">
      {schema && (
        <pre
          dir="ltr"
          tabIndex={0}
          aria-label={t('practice.drill.sqlSchema')}
          data-testid="drill-sql-schema"
          className="max-h-48 overflow-auto whitespace-pre-wrap rounded-xl border border-border bg-muted/40 p-3 text-xs"
        >
          {schema}
        </pre>
      )}
      <label className="flex flex-col gap-1 text-sm font-medium text-foreground">
        {t('practice.drill.sqlLabel')}
        <textarea
          dir="ltr"
          rows={5}
          spellCheck={false}
          autoComplete="off"
          autoCapitalize="off"
          value={value}
          disabled={disabled}
          maxLength={1000}
          onChange={(e) => onChange(e.target.value)}
          className="rounded-lg border border-border bg-background px-3 py-2 font-mono text-sm focus:outline-none focus:ring-2 focus:ring-primary"
          data-testid="drill-sql"
        />
        <span className="text-xs font-normal text-muted-foreground">{t('practice.drill.sqlHelp')}</span>
      </label>
    </div>
  );
}
