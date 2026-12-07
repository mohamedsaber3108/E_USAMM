import { useEffect, useState, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { Button } from '@/components/ui/button';
import { Drawer, DrawerClose, DrawerContent, DrawerDescription, DrawerTitle, DrawerTrigger } from '@/components/ui/drawer';

const QUERY = '(max-width: 767px)';

/** True under 768 px. False where matchMedia is missing (tests, old browsers). */
export function useNarrow(): boolean {
  const [narrow, setNarrow] = useState(() => typeof window !== 'undefined' && !!window.matchMedia?.(QUERY).matches);
  useEffect(() => {
    const mq = window.matchMedia?.(QUERY);
    if (!mq) return;
    const on = () => setNarrow(mq.matches);
    on();
    mq.addEventListener?.('change', on);
    return () => mq.removeEventListener?.('change', on);
  }, []);
  return narrow;
}

/** P01-S2-T03: under 768 px the lesson map opens as a bottom sheet. Wider screens render the children inline. */
export default function MapSheet({ children }: { children: (close: () => void) => ReactNode }) {
  const { t } = useTranslation();
  const narrow = useNarrow();
  const [open, setOpen] = useState(false);
  if (!narrow) return <>{children(() => {})}</>;
  return (
    <Drawer open={open} onOpenChange={setOpen}>
      <DrawerTrigger asChild>
        <Button type="button" variant="outline" className="m-4 min-h-11">{t('learn.flow.openLessons')}</Button>
      </DrawerTrigger>
      <DrawerContent className="max-h-[85vh]">
        <DrawerTitle className="sr-only">{t('learn.sidebar')}</DrawerTitle>
        <DrawerDescription className="sr-only">{t('learn.explore.title')}</DrawerDescription>
        <div className="overflow-y-auto">{children(() => setOpen(false))}</div>
        <DrawerClose asChild>
          <Button type="button" variant="outline" className="m-4 min-h-11">{t('learn.flow.closeLessons')}</Button>
        </DrawerClose>
      </DrawerContent>
    </Drawer>
  );
}
