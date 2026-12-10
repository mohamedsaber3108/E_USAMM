import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useAuth } from '@/contexts/AuthContext';
import { aiCostApi } from '@/api/aiCost';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import OverrideForm from './OverrideForm';
import { btnClass, primaryClass, useGuarded } from './useGuarded';

export const BULK_MAX = 200; // the API takes at most 200 users per call

/** Users list: with rows ticked, set one AI limit override for all of them. Super Admin only. */
export default function BulkOverrideBar({ userIds, staffIds = [], onClear, onDone }: {
  userIds: number[];
  /** Ids known to be staff. A selected id missing here counts as not staff. */
  staffIds?: number[];
  onClear: () => void;
  onDone?: () => void;
}) {
  const { t } = useTranslation();
  const { user } = useAuth();
  const { ask, dialog } = useGuarded();
  const [open, setOpen] = useState(false);
  if (!user?.is_superuser || userIds.length === 0) return null;
  const tooMany = userIds.length > BULK_MAX;

  return (
    <div className="mb-4 flex flex-wrap items-center gap-3 rounded-md border border-teal-600 p-3 text-sm" data-testid="aic-bulk-bar">
      <span className="text-start">{t('aiCost.bulkSelected', { count: userIds.length })}</span>
      <button type="button" className={primaryClass} disabled={tooMany} onClick={() => setOpen(true)}>
        {t('aiCost.bulkSet')}
      </button>
      <button type="button" className={btnClass} onClick={onClear}>{t('aiCost.bulkClear')}</button>
      {tooMany && <span role="alert" className="text-red-600">{t('aiCost.bulkTooMany', { max: BULK_MAX })}</span>}
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent className="max-h-[90vh] overflow-y-auto sm:max-w-lg">
          <DialogHeader>
            <DialogTitle className="text-start">{t('aiCost.bulkSet')}</DialogTitle>
            <DialogDescription className="text-start">{t('aiCost.bulkSelected', { count: userIds.length })}</DialogDescription>
          </DialogHeader>
          <OverrideForm
            idPrefix="aic-bulk"
            allowUnlimited={userIds.every((id) => staffIds.includes(id))}
            submitLabel={t('aiCost.setOverride')}
            onSubmit={(b) =>
              ask({
                title: t('aiCost.bulkSet'),
                confirmLabel: t('aiCost.save'),
                run: (reason) => aiCostApi.userOverrides({ ...b, user_ids: userIds, reason }),
                after: () => { setOpen(false); onDone?.(); onClear(); },
              })
            }
          />
          {dialog}
        </DialogContent>
      </Dialog>
    </div>
  );
}
