import { useId } from 'react';
import { useTranslation } from 'react-i18next';
import { Switch } from '@/components/ui/switch';
import { useReduceMotionSwitch, writeMotionData } from '@/lib/motionData';

/**
 * WT-40: body of the "Motion and data" Profile section (Profile.tsx shows it only with
 * VITE_WT_MOTION_DATA=1). Today it holds the "Reduce motion" switch. WT-22 adds "Save data" here.
 */
export default function MotionDataSection() {
  const { t } = useTranslation();
  const id = useId();
  const on = useReduceMotionSwitch();
  return (
    <div className="flex items-start justify-between gap-4">
      <div>
        <label htmlFor={id} className="font-medium">{t('wt40.reduceMotion.label')}</label>
        <p className="text-sm text-muted-foreground">{t('wt40.reduceMotion.help')}</p>
      </div>
      <Switch id={id} checked={on} onCheckedChange={v => writeMotionData({ reduceMotion: v })} />
    </div>
  );
}
