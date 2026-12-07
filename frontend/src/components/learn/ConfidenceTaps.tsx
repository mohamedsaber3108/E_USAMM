import { useTranslation } from 'react-i18next';

interface Props {
  value: number | null;
  onChange: (value: number | null) => void;
  disabled?: boolean;
}

/**
 * P02 S2 T07 (ADR-P02-002): optional "how sure are you" 1 to 4. It is never required: Submit works
 * without a tap, so the learner who is sure clicks nothing extra. A second tap on the same level clears it.
 */
export default function ConfidenceTaps({ value, onChange, disabled }: Props) {
  const { t } = useTranslation();
  return (
    <div role="group" aria-label={t('learn.confidence.label')} className="space-y-1">
      <p className="text-sm text-muted-foreground">{t('learn.confidence.label')}</p>
      <div className="flex flex-wrap gap-2">
        {[1, 2, 3, 4].map(level => (
          <button
            key={level}
            type="button"
            aria-pressed={value === level}
            disabled={disabled}
            onClick={() => onChange(value === level ? null : level)}
            className={`border rounded-lg px-3 min-h-11 text-sm ${value === level ? 'border-teal-600 bg-teal-50 dark:bg-teal-900/30 font-semibold' : ''}`}
          >
            {t(`learn.confidence.c${level}`)}
          </button>
        ))}
      </div>
    </div>
  );
}
