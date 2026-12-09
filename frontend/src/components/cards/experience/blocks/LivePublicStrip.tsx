import { useTranslation } from 'react-i18next';
import type { Lang } from '../types';
import type { LiveState } from './liveState';

interface StripProps {
  live?: LiveState;
  lang: Lang;
  reducedMotion: boolean;
}

/**
 * Public strip (RQ-063, P21-A3-T3): the one line the audience sees above a live card.
 * Join code, whether answers are open, how many are in the room, and how the screen updates.
 * Numbers and a short code only. It never shows an answer or a name. React escapes the code.
 */
export function LivePublicStrip({ live, lang, reducedMotion }: StripProps) {
  const { t } = useTranslation();
  const status = live?.status ?? 'idle';
  const code = (live?.joinCode ?? '').replace(/[^A-Za-z0-9-]/g, '').slice(0, 12);
  return (
    <div data-testid="live-strip" data-status={status} data-reduced-motion={reducedMotion ? 'true' : 'false'}
      dir={lang === 'ar' ? 'rtl' : 'ltr'} role="status"
      className="flex flex-wrap items-center gap-x-4 gap-y-1 border rounded-md px-3 py-2 text-sm">
      <span data-testid="strip-state" className="font-medium">
        <span aria-hidden="true" className={`inline-block h-2 w-2 rounded-full me-2 ${status === 'open' ? 'bg-green-600' : 'bg-muted-foreground'} ${status === 'open' && !reducedMotion ? 'animate-pulse' : ''}`} />
        {t(`learn.experience.live.status.${status}`)}
      </span>
      {code && (
        <span data-testid="strip-code">
          {t('learn.experience.live.join')}: <bdi dir="ltr" className="font-mono tracking-widest">{code}</bdi>
        </span>
      )}
      {typeof live?.participants === 'number' && (
        <span data-testid="strip-people">{t('learn.experience.live.people', { n: String(live.participants) })}</span>
      )}
      <span data-testid="strip-transport" className="opacity-70">
        {live?.transport === 'poll' ? t('learn.experience.live.polling') : t('learn.experience.live.socket')}
      </span>
    </div>
  );
}
