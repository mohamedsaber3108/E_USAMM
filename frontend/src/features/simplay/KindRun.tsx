import { useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import DecisionTreePlay from './DecisionTreePlay';
import KindDebrief from './KindDebrief';
import NegotiationPlay from './NegotiationPlay';
import ResourceAllocationPlay from './ResourceAllocationPlay';
import { sendKindAction, startKindRun, type KindRun as Run, type NegotiationState, type NegotiationView, type ResourceView, type TreeView } from './kindsApi';
import { newActionId } from './operateApi';

// One run of a P25-F kind: start, play with the kind's own controls, then the debrief.
export default function KindRun({ scenario }: { scenario: string }) {
  const { t, i18n } = useTranslation();
  const lang = (i18n.language || 'en').startsWith('ar') ? 'ar' : 'en';
  const [run, setRun] = useState<Run | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // A move that failed is retried with the SAME id, so the server counts it once.
  const pending = useRef<{ key: string; id: string } | null>(null);

  const guard = async (fn: () => Promise<void>, key: string) => {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      await fn();
    } catch {
      setError(t(key));
    } finally {
      setBusy(false);
    }
  };

  const begin = () => guard(async () => setRun(await startKindRun(scenario, lang)), 'simKinds.startError');

  const act = (action: Record<string, unknown>) =>
    guard(async () => {
      if (!run) return;
      const key = JSON.stringify(action);
      const id = pending.current && pending.current.key === key ? pending.current.id : newActionId();
      pending.current = { key, id };
      const next = await sendKindAction(run.session_id, id, action, lang);
      pending.current = null;
      setRun(next);
    }, 'simKinds.actionError');

  if (!run) {
    return (
      <div>
        <button type="button" onClick={begin} disabled={busy}
          className="rounded bg-primary px-4 py-2 text-primary-foreground focus-ring disabled:opacity-50">
          {t('simKinds.start')}
        </button>
        {error && <p role="alert" className="mt-2">{error}</p>}
      </div>
    );
  }

  const done = run.status === 'completed';
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">{run.title}</h1>
      <p>{run.intro}</p>
      {error && <p role="alert">{error}</p>}
      {done ? (
        <>
          <p role="status" className="font-semibold">{t('simKinds.result.score', { score: Math.round(run.state.score ?? 0) })}</p>
          <KindDebrief sessionId={run.session_id} onAgain={() => { setRun(null); pending.current = null; }} />
        </>
      ) : run.kind === 'decision_tree' ? (
        <DecisionTreePlay view={run.view as TreeView} busy={busy} onChoose={(choice) => act({ choice })} />
      ) : run.kind === 'negotiation' ? (
        <NegotiationPlay view={run.view as NegotiationView} state={run.state as unknown as NegotiationState} busy={busy}
          onOffer={(offer) => act({ action: 'offer', offer })}
          onAccept={() => act({ action: 'accept' })} onWalk={() => act({ action: 'walk' })} />
      ) : (
        <ResourceAllocationPlay view={run.view as ResourceView} budget={Number(run.state.budget)} busy={busy}
          onSubmit={(allocations) => act({ allocations })} />
      )}
    </div>
  );
}
