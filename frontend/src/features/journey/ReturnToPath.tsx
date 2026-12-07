import { useTranslation } from 'react-i18next';
import { Button } from '@/components/ui/button';

/** Shown when the learner is off the guided next card. Click goes back to it. */
export default function ReturnToPath({ nextTitle, onReturn }: { nextTitle?: string; onReturn: () => void }) {
  const { t } = useTranslation();
  return (
    <div className="flex flex-wrap items-center gap-2 rounded-lg border border-teal-300 bg-teal-50 dark:bg-teal-900/30 p-3 text-sm">
      <span>{nextTitle ? t('learn.explore.offPathNext', { title: nextTitle }) : t('learn.explore.offPath')}</span>
      <Button type="button" variant="outline" className="ms-auto min-h-11" onClick={onReturn}>
        {t('learn.explore.returnToPath')}
      </Button>
    </div>
  );
}
