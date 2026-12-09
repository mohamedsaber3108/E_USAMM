import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { getStakeholderDebrief, type StakeholderDebriefData } from './stakeholdersApi';

// What happened, why, what experts do, next time. All text comes from the run's own turns.
export default function StakeholderDebrief({ sessionId, onAgain }: { sessionId: number; onAgain?: () => void }) {
  const { t, i18n } = useTranslation();
  const lang = (i18n.language || 'en').startsWith('ar') ? 'ar' : 'en';
  const [data, setData] = useState<StakeholderDebriefData | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let live = true;
    getStakeholderDebrief(sessionId, lang)
      .then((d) => live && setData(d))
      .catch(() => live && setFailed(true));
    return () => {
      live = false;
    };
  }, [sessionId, lang]);

  if (failed) return <p role="alert">{t('simStakeholders.debrief.error')}</p>;
  if (!data) return <p role="status">{t('simStakeholders.debrief.loading')}</p>;
  return (
    <article data-testid="sh-debrief" className="space-y-6">
      <h2 className="text-xl font-bold">{t('simStakeholders.debrief.title')}</h2>

      <section aria-labelledby="shd-happened">
        <h3 id="shd-happened" className="font-semibold">{t('simStakeholders.debrief.happened')}</h3>
        {data.what_happened.map((r) => (
          <details key={r.round} className="mt-2 rounded border p-2" open={r.round === data.focus_round}>
            <summary>
              {t('simStakeholders.debrief.round', { n: r.round })} · {t(`simStakeholders.rounds.${r.kind}Short`)} ·{' '}
              <bdi dir="ltr">{r.score}</bdi>
            </summary>
            <ol className="mt-2 space-y-1">
              {r.turns.map((x) => (
                <li key={x.tick} className="text-sm">
                  {t('simStakeholders.panel.step', { n: x.tick })} · {x.stakeholder} · {t(`simStakeholders.approach.${x.approach}`)}
                  {' · '}<bdi dir="ltr">{x.trust_before} → {x.trust_after}</bdi>
                </li>
              ))}
            </ol>
          </details>
        ))}
      </section>

      <section aria-labelledby="shd-why">
        <h3 id="shd-why" className="font-semibold">{t('simStakeholders.debrief.why')}</h3>
        <ul className="mt-1 list-disc ps-5">
          {data.why.map((w, i) => <li key={`${w.code}-${i}`}>{w.text}</li>)}
        </ul>
      </section>

      <section aria-labelledby="shd-experts">
        <h3 id="shd-experts" className="font-semibold">{t('simStakeholders.debrief.experts')}</h3>
        <p>
          {t('simStakeholders.debrief.yourScore')}: <bdi dir="ltr">{data.experts.your_score}</bdi> ·{' '}
          {t('simStakeholders.debrief.expertScore')}: <bdi dir="ltr">{data.experts.score}</bdi>
        </p>
        <ul className="mt-1 list-disc ps-5">
          {data.experts.moves.map((m) => <li key={m.stakeholder}>{m.text}</li>)}
        </ul>
      </section>

      <section aria-labelledby="shd-next">
        <h3 id="shd-next" className="font-semibold">{t('simStakeholders.debrief.next')}</h3>
        <ul className="mt-1 list-disc ps-5">
          {data.next_time.map((x) => <li key={x}>{x}</li>)}
        </ul>
        {data.can_rerun && onAgain && (
          <button type="button" onClick={onAgain}
            className="mt-3 rounded bg-primary px-4 py-2 text-primary-foreground focus-ring">
            {t('simStakeholders.debrief.again')}
          </button>
        )}
      </section>
    </article>
  );
}
