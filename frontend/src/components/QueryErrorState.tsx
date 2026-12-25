import { useTranslation } from 'react-i18next';

interface QueryErrorStateProps {
  onRetry: () => void;
  testId?: string;
  className?: string;
}

/**
 * Shown when a page's main request fails. A failed request is not an empty
 * list, so say so and offer a retry (E0-5, same pattern as the catalogue).
 */
export default function QueryErrorState({ onRetry, testId = 'query-error', className = '' }: QueryErrorStateProps) {
  const { t } = useTranslation();
  return (
    <div className={`text-center py-16 ${className}`} role="alert" data-testid={testId}>
      <p className="text-lg font-medium text-foreground mb-4">{t('queryError.message')}</p>
      <button
        type="button"
        onClick={() => onRetry()}
        className="rounded-lg border border-border px-5 py-2 text-sm font-medium text-foreground hover:bg-accent"
      >
        {t('catalogRetry.button')}
      </button>
    </div>
  );
}
