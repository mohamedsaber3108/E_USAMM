import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { getKindDebrief, type DebriefRow, type KindDebriefData } from './kindsApi';

const DealTable = ({ rows, label }: { rows: DebriefRow[]; label: string }) => (
  <table className="mt-1 w-full text-sm">
    <caption className="text-start font-semibold">{label}</caption>
    <tbody>
      {rows.map((r) => (
        <tr key={r.id}>
          <th scope="row" className="text-start font-normal">{r.name}</th>
          <td><bdi dir="ltr">{r.value}</bdi> {r.unit}</td>
        </tr>
      ))}
    </tbody>
  </table>
);

// After the run: your score next to the best play, what happened, and tips. Hidden values show here only.
export default function KindDebrief({ sessionId, onAgain }: { sessionId: number; onAgain: () => void }) {
  const { t, i18n } = useTranslation();
  const lang = (i18n.language || 'en').startsWith('ar') ? 'ar' : 'en';
  const [data, setData] = useState<KindDebriefData | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let live = true;
    getKindDebrief(sessionId, lang)
      .then((d) => live && setData(d))
      .catch(() => live && setFailed(true));
    return () => {
      live = false;
    };
  }, [sessionId, lang]);

  if (failed) return <p role="alert">{t('simKinds.debrief.loadError')}</p>;
  if (!data) return <p role="status">{t('simKinds.loading')}</p>;
  const d = data.detail;
  return (
    <section aria-labelledby="kind-debrief" data-testid="kind-debrief" className="space-y-3">
      <h2 id="kind-debrief" className="text-xl font-bold">{t('simKinds.debrief.title')}</h2>
      <p className="font-semibold" data-testid="kind-debrief-score">
        {t('simKinds.debrief.yourScore', { score: Math.round(data.score) })} · {t('simKinds.debrief.expertScore', { score: Math.round(data.expert_score) })}
      </p>

      {data.kind === 'decision_tree' && d.steps && (
        <>
          <h3 className="font-semibold">{t('simKinds.debrief.yourPath')}</h3>
          <ol className="list-decimal ps-5 space-y-1">
            {d.steps.map((s, i) => (
              <li key={i} className="text-sm">
                {s.label} ({t('simKinds.debrief.points', { n: s.points })})
                {s.better && <span className="block text-muted-foreground">{t('simKinds.debrief.better', { label: s.better })}</span>}
              </li>
            ))}
          </ol>
          <h3 className="font-semibold">{t('simKinds.debrief.expertPath')}</h3>
          <ol className="list-decimal ps-5 space-y-1">
            {(d.expert_path ?? []).map((s, i) => <li key={i} className="text-sm">{s.label}</li>)}
          </ol>
        </>
      )}

      {data.kind === 'negotiation' && (
        <>
          <p>{t(`simKinds.debrief.outcome.${d.outcome ?? 'timeout'}`)}</p>
          {d.agreement && d.agreement_value != null && <p>{t('simKinds.debrief.dealValue', { n: d.agreement_value })}</p>}
          <p>{t('simKinds.debrief.batna', { n: d.batna_value ?? 0 })}</p>
          {d.agreement && <DealTable rows={d.agreement} label={t('simKinds.debrief.yourDeal')} />}
          {d.expert_agreement && <DealTable rows={d.expert_agreement} label={t('simKinds.debrief.bestDeal')} />}
        </>
      )}

      {data.kind === 'resource_allocation' && d.rows && (
        <table className="w-full text-sm" data-testid="kind-debrief-rows">
          <caption className="text-start font-semibold">{t('simKinds.debrief.yourSplit')}</caption>
          <thead>
            <tr>
              <th scope="col" className="text-start">{t('simKinds.debrief.category')}</th>
              <th scope="col" className="text-start">{t('simKinds.debrief.yours')}</th>
              <th scope="col" className="text-start">{t('simKinds.debrief.best')}</th>
            </tr>
          </thead>
          <tbody>
            {d.rows.map((r) => (
              <tr key={r.id} className={r.id === d.biggest_gap ? 'bg-muted font-semibold' : ''}>
                <th scope="row" className="text-start font-normal">{r.name}</th>
                <td><bdi dir="ltr">{r.yours}</bdi></td>
                <td><bdi dir="ltr">{r.best}</bdi></td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      <h3 className="font-semibold">{t('simKinds.debrief.tipsTitle')}</h3>
      <ul className="list-disc ps-5 space-y-1">
        {data.tips.map((code) => <li key={code} className="text-sm">{t(`simKinds.tips.${code}`)}</li>)}
      </ul>
      <button type="button" onClick={onAgain}
        className="rounded bg-primary px-4 py-2 text-primary-foreground focus-ring">
        {t('simKinds.debrief.again')}
      </button>
    </section>
  );
}
