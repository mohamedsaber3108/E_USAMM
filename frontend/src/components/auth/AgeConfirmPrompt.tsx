import { useTranslation } from 'react-i18next';

// Inline 18+ prompt (same copy and markup as SocialLoginButtons). Ticking the box calls onConfirm,
// and the caller sends the login again with age_confirmed=true.
export default function AgeConfirmPrompt({ onConfirm }: { onConfirm: () => void }) {
  const { t } = useTranslation();
  return (
    <div className="space-y-2">
      <p role="alert" className="bg-destructive/10 text-destructive text-sm rounded-lg p-3">
        {t('legalConsent.mustBe18')}
      </p>
      <label className="flex items-start gap-2.5 text-sm text-muted-foreground cursor-pointer">
        <input
          type="checkbox"
          id="cognito_age_confirmed"
          checked={false}
          onChange={(e) => { if (e.target.checked) onConfirm(); }}
          className="mt-0.5 h-4 w-4 rounded border-border text-primary focus:ring-2 focus:ring-primary/40"
        />
        <span>{t('legalConsent.ageConfirm')}</span>
      </label>
    </div>
  );
}
