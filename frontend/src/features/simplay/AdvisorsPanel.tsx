import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  consult, getAdvisors, newActionId,
  type AdvisorsInfo, type SessionView,
} from './operateApi';

interface Props {
  sessionId: number;
  lang: string;
  ticksLeft: number;
  disabled?: boolean;
  onView: (v: SessionView) => void; // a consult spends steps, so the stage state changes
}

// The cost is shown before the learner confirms. The panel is hidden when the scenario has no advisors.
export default function AdvisorsPanel({ sessionId, lang, ticksLeft, disabled, onView }: Props) {
  const { t } = useTranslation();
  const [info, setInfo] = useState<AdvisorsInfo | null>(null);
  const [asking, setAsking] = useState<string | null>(null); // advisor waiting for confirm
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<'denied' | 'failed' | null>(null);
  const retryId = useRef<{ advisor: string; id: string } | null>(null);

  useEffect(() => {
    let live = true;
    getAdvisors(sessionId, lang)
      .then((i) => live && setInfo(Array.isArray(i?.advisors) ? i : null))
      .catch(() => live && setInfo(null));
    return () => {
      live = false;
    };
  }, [sessionId, lang]);

  if (!info || info.advisors.length === 0) return null;

  const left = info.remaining; // null = unlimited
  const noneLeft = left !== null && left <= 0;

  async function confirm(key: string) {
    // A failed send is retried with the same consult id, so it is charged once.
    const id = retryId.current?.advisor === key ? retryId.current.id : newActionId();
    retryId.current = { advisor: key, id };
    setBusy(true);
    setError(null);
    try {
      const r = await consult(sessionId, id, key, lang);
      retryId.current = null;
      setAsking(null);
      onView(r);
      const fresh = await getAdvisors(sessionId, lang);
      if (Array.isArray(fresh?.advisors)) setInfo(fresh);
    } catch (e) {
      setError((e as { response?: { status?: number } })?.response?.status === 403 ? 'denied' : 'failed');
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-labelledby="sim-advisors" data-testid="advisors-panel">
      <h2 id="sim-advisors" className="text-lg font-bold">{t('simPlayV2.advisors.title')}</h2>
      <p aria-live="polite">
        {left === null
          ? t('simPlayV2.advisors.unlimited')
          : <>{t('simPlayV2.advisors.remaining')}: <bdi dir="ltr">{left}</bdi></>}
      </p>
      {noneLeft && <p role="status">{t('simPlayV2.advisors.noneLeft')}</p>}
      {error && (
        <p role="alert">{t(error === 'denied' ? 'simPlayV2.advisors.denied' : 'simPlayV2.advisors.error')}</p>
      )}
      <ul className="mt-2 space-y-3">
        {info.advisors.map((a) => {
          const tooCostly = a.cost.ticks > ticksLeft;
          const off = disabled || busy || noneLeft || tooCostly;
          return (
            <li key={a.key} className="rounded border p-3">
              <h3 className="font-bold">{a.name}</h3>
              {a.viewpoint && <p>{a.viewpoint}</p>}
              {a.limits && <p className="text-sm">{t('simPlayV2.advisors.limits')}: {a.limits}</p>}
              <p className="text-sm">
                {t('simPlayV2.advisors.cost')}: <bdi dir="ltr">{a.cost.ticks}</bdi> {t('simPlayV2.advisors.steps')}
              </p>
              {asking === a.key ? (
                <div className="mt-2 flex flex-wrap items-center gap-2" role="group">
                  <span>{t('simPlayV2.advisors.confirmText')}</span>
                  <button type="button" className="rounded bg-primary px-3 py-1 text-primary-foreground"
                    disabled={off} onClick={() => confirm(a.key)}>
                    {t('simPlayV2.advisors.confirm')}
                  </button>
                  <button type="button" className="rounded border px-3 py-1" disabled={busy}
                    onClick={() => setAsking(null)}>
                    {t('simPlayV2.advisors.cancel')}
                  </button>
                </div>
              ) : (
                <button type="button" className="mt-2 rounded border px-3 py-1" disabled={off}
                  onClick={() => { setError(null); setAsking(a.key); }}>
                  {t('simPlayV2.advisors.ask')}
                  <span className="sr-only"> {a.name}</span>
                </button>
              )}
              {tooCostly && <p className="text-sm">{t('simPlayV2.advisors.notEnoughSteps')}</p>}
            </li>
          );
        })}
      </ul>
      <h3 className="mt-4 font-bold">{t('simPlayV2.advisors.history')}</h3>
      {info.history.length === 0 ? (
        <p>{t('simPlayV2.advisors.historyEmpty')}</p>
      ) : (
        <ol className="mt-1 space-y-2">
          {info.history.map((h) => {
            const who = info.advisors.find((a) => a.key === h.advisor)?.name ?? h.advisor;
            return (
              <li key={h.id} className="rounded border p-2">
                <span className="font-bold">{t('simPlayV2.debrief.step')} <bdi dir="ltr">{h.tick}</bdi> - {who}</span>
                <span className="block">{h.text}</span>
              </li>
            );
          })}
        </ol>
      )}
    </section>
  );
}
