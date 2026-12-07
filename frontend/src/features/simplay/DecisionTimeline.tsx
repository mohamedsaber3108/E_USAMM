import { useTranslation } from 'react-i18next';
import type { Debrief } from './debriefApi';

// One list ordered by step: your decisions, advisor consults and events from the world.
export default function DecisionTimeline({ data }: { data: Pick<Debrief, 'timeline' | 'events'> }) {
  const { t } = useTranslation();
  const rows = [
    ...data.timeline.map((r) => ({ ...r, order: 0 })),
    ...data.events.map((e) => ({ kind: 'event' as const, id: e.id, tick: e.tick, text: e.message, order: 1 })),
  ].sort((a, b) => a.tick - b.tick || a.order - b.order);
  return (
    <section aria-labelledby="debrief-timeline">
      <h2 id="debrief-timeline" className="text-lg font-bold">{t('simPlayV2.debrief.timeline')}</h2>
      {rows.length === 0 ? (
        <p>{t('simPlayV2.debrief.timelineEmpty')}</p>
      ) : (
        <ol className="mt-2 space-y-2">
          {rows.map((r) => (
            <li key={`${r.kind}-${r.id}-${r.tick}`} className="rounded border p-2">
              <span className="font-bold">{t('simPlayV2.debrief.step')} <bdi dir="ltr">{r.tick}</bdi></span>
              {' - '}
              {r.kind === 'decision' && (
                <span>{t('simPlayV2.debrief.decision')}: {r.action} = <bdi dir="ltr">{r.value}</bdi></span>
              )}
              {r.kind === 'consult' && (
                <span>{t('simPlayV2.debrief.consult')}: {r.advisor}
                  {r.text ? <span className="block">{r.text}</span> : null}</span>
              )}
              {r.kind === 'event' && <span>{t('simPlayV2.debrief.event')}: {r.text}</span>}
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
