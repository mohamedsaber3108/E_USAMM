import { useTranslation } from 'react-i18next';
import type { SimEvent } from './operateApi';

/** Events as an inbox list, newest first. */
export default function EventInbox({ events }: { events: SimEvent[] }) {
  const { t } = useTranslation();
  const rows = [...events].reverse();
  return (
    <section aria-labelledby="sim-inbox-h">
      <h2 id="sim-inbox-h" className="text-lg font-semibold">{t('simPlayV2.operate.inbox')}</h2>
      {rows.length === 0 ? (
        <p role="status" className="mt-1">{t('simPlayV2.operate.inboxEmpty')}</p>
      ) : (
        <ul className="mt-1 space-y-2" role="log" aria-live="polite">
          {rows.map((e, i) => (
            <li key={`${e.id}-${e.tick}-${i}`} className="rounded border p-2">
              <span className="text-xs">
                {t('simPlayV2.operate.tick')} <bdi dir="ltr">{e.tick}</bdi>
              </span>
              <p>{e.message}</p>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
