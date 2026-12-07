import { useEffect, useState } from 'react';
import { Navigate, useParams, useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useMachine } from '@xstate/react';
import client from '@/api/client';
import { briefingPath, scenarioOfSlug, simPlayMachine } from '@/features/simplay/machine';
import DebriefStage from '@/features/simplay/DebriefStage';
import OperateStage from '@/features/simplay/OperateStage';
import { createSession, type SessionView } from '@/features/simplay/operateApi';
import BriefingStage, { type BriefingData } from '@/features/simplay/BriefingStage';

export default function SimulationPlayV2() {
  const { slug = '' } = useParams<{ slug: string }>();
  const [query] = useSearchParams();
  // Daily Challenge link: ?seed=<whole number>&difficulty=easy|standard|hard. Anything else is ignored.
  const rawSeed = query.get('seed');
  const rawDifficulty = query.get('difficulty');
  const dailyParams = {
    ...(rawSeed && /^\d{1,18}$/.test(rawSeed) ? { seed: Number(rawSeed) } : {}),
    ...(rawDifficulty && ['easy', 'standard', 'hard'].includes(rawDifficulty) ? { difficulty: rawDifficulty } : {}),
  };
  const { t, i18n } = useTranslation();
  const [snapshot, send] = useMachine(simPlayMachine);
  const [data, setData] = useState<BriefingData | null>(null);
  const [gone, setGone] = useState(false);
  const [failed, setFailed] = useState(false);
  const [session, setSession] = useState<SessionView | null>(null);
  const [starting, setStarting] = useState(false);
  const [startFailed, setStartFailed] = useState(false);

  // The session is created only when the learner starts, not when the briefing loads.
  const startSession = () => {
    if (starting) return;
    setStarting(true);
    setStartFailed(false);
    createSession(scenarioOfSlug(slug), dailyParams)
      .then((s) => {
        setSession(s);
        send({ type: 'START' });
      })
      .catch(() => setStartFailed(true))
      .finally(() => setStarting(false));
  };

  useEffect(() => {
    let live = true;
    const lang = (i18n.language || 'en').startsWith('ar') ? 'ar' : 'en';
    client
      .get(briefingPath(slug), { params: { lang } })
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
    <main className={`mx-auto p-6 ${stage === 'operate' ? 'max-w-5xl' : 'max-w-3xl'}`}>
      <p className="text-sm">{t(`simPlayV2.stage.${stage}`)}</p>
      {stage === 'briefing' ? (
        <>
          <BriefingStage data={data} onStart={startSession} />
          {startFailed && <p role="alert" className="mt-2">{t('simPlayV2.startError')}</p>}
        </>
      ) : stage === 'operate' && session ? (
        <OperateStage initial={session} onFinished={(id) => {
          // After a rewind the finished run is a new session, not the one the page started.
          if (typeof id === 'number') setSession((s) => (s ? { ...s, session_id: id } : s));
          send({ type: 'NEXT' });
        }} />
      ) : stage === 'debrief' && session ? (
        <DebriefStage sessionId={session.session_id} />
      ) : (
        <div>
          <p role="status" className="mt-4">{t('simPlayV2.comingNext')}</p>
          <button type="button" className="mt-4 rounded border px-4 py-2" onClick={() => send({ type: 'NEXT' })}>
            {t('simPlayV2.continue')}
          </button>
        </div>
      )}
    </main>
  );
}
