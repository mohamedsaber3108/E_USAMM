import { useEffect, useState } from 'react';
import { Navigate, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useMachine } from '@xstate/react';
import client from '@/api/client';
import { simPlayMachine } from '@/features/simplay/machine';
import BriefingStage, { type BriefingData } from '@/features/simplay/BriefingStage';

// A slug such as marketing-budget-v2 names the scenario marketing_budget_v2.
const scenarioOf = (slug: string) => slug.replace(/-/g, '_');

export default function SimulationPlayV2() {
  const { slug = '' } = useParams<{ slug: string }>();
  const { t, i18n } = useTranslation();
  const [snapshot, send] = useMachine(simPlayMachine);
  const [data, setData] = useState<BriefingData | null>(null);
  const [gone, setGone] = useState(false);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let live = true;
    const lang = (i18n.language || 'en').startsWith('ar') ? 'ar' : 'en';
    client
      .get(`/simulations/sim/v2/scenarios/${encodeURIComponent(scenarioOf(slug))}/briefing/`, { params: { lang } })
      .then((r) => live && setData(r.data))
      .catch((e) => {
        if (!live) return;
        // 404: the flag is off, or there is no published briefing. Send the learner to the detail page.
        if (e?.response?.status === 404) setGone(true);
        else setFailed(true);
      });
    return () => {
      live = false;
    };
  }, [slug, i18n.language]);

  if (gone) return <Navigate to={`/simulations/${slug}`} replace />;
  if (failed) return <p role="alert" className="p-6">{t('simPlayV2.loadError')}</p>;
  if (!data) return <p role="status" className="p-6">{t('simPlayV2.loading')}</p>;

  const stage = String(snapshot.value);
  return (
    <main className="mx-auto max-w-3xl p-6">
      <p className="text-sm">{t(`simPlayV2.stage.${stage}`)}</p>
      {stage === 'briefing' ? (
        <BriefingStage data={data} onStart={() => send({ type: 'NEXT' })} />
      ) : (
        <div>
          <p role="status" className="mt-4">{t('simPlayV2.comingNext')}</p>
          {stage !== 'debrief' && (
            <button type="button" className="mt-4 rounded border px-4 py-2" onClick={() => send({ type: 'NEXT' })}>
              {t('simPlayV2.continue')}
            </button>
          )}
        </div>
      )}
    </main>
  );
}
