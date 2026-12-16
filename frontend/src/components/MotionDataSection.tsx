import { useId } from 'react';
import { useTranslation } from 'react-i18next';
import { Switch } from '@/components/ui/switch';
import { useReduceMotionSwitch, writeMotionData } from '@/lib/motionData';
import { useSaveData } from '@/lib/dataSaver';

/**
 * WT-40: body of the "Motion and data" Profile section (Profile.tsx shows it only with
 * VITE_WT_MOTION_DATA=1). Holds the "Reduce motion" switch (WT-40) and "Save data" (WT-22).
 */
export default function MotionDataSection() {
  const { t } = useTranslation();
  const id = useId();
  const saveId = useId();
  const on = useReduceMotionSwitch();
  const saveOn = useSaveData();
  return (
    <div className="space-y-4">
      <div className="flex items-start justify-between gap-4">
        <div>
          <label htmlFor={id} className="font-medium">{t('wt40.reduceMotion.label')}</label>
          <p className="text-sm text-muted-foreground">{t('wt40.reduceMotion.help')}</p>
        </div>
        <Switch id={id} checked={on} onCheckedChange={v => writeMotionData({ reduceMotion: v })} />
      </div>
      <div className="flex items-start justify-between gap-4">
        <div>
          <label htmlFor={saveId} className="font-medium">{t('wt22.saveData.label')}</label>
          <p className="text-sm text-muted-foreground">{t('wt22.saveData.help')}</p>
        </div>
        <Switch id={saveId} checked={saveOn} onCheckedChange={v => writeMotionData({ saveData: v })} />
      </div>
    </div>
  );
}
