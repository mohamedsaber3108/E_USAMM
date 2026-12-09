import { useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { newActionId } from './operateApi';
import StakeholderDebrief from './StakeholderDebrief';
import StakeholdersPanel from './StakeholdersPanel';
import { ReportCard, RoundsBar } from './RoundsBar';
import { closeRound, sendTurn, startRun, type Approach, type RunView } from './stakeholdersApi';

// One stakeholder run: briefing, panel, rounds with report cards, then the debrief.
export default function StakeholderRun({ scenario }: { scenario: string }) {
  const { t, i18n } = useTranslation();
  const lang = (i18n.language || 'en').startsWith('ar') ? 'ar' : 'en';
  const [view, setView] = useState<RunView | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // Index of the closed round whose report card is on screen (the learner reads it, then continues).
  const [reading, setReading] = useState<number | null>(null);
  const [debrief, setDebrief] = useState(false);
  // A turn that failed is retried with the SAME id, so the server counts it once.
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

  const begin = () =>
    guard(async () => {
      setView(await startRun(scenario, lang));
      setReading(null);
      setDebrief(false);
    }, 'simStakeholders.startError');

  const turn = (stakeholder: string, approach: Approach, message: string) =>
    guard(async () => {
      if (!view) return;
      const key = `${stakeholder}:${approach}:${message}`;
      const id = pending.current && pending.current.key === key ? pending.current.id : newActionId();
      pending.current = { key, id };
      const next = await sendTurn(view.session_id, { turn_id: id, stakeholder, approach, ...(message ? { message } : {}) }, lang);
      pending.current = null;
      setView(next);
    }, 'simStakeholders.turnError');

  const close = () =>
    guard(async () => {
      if (!view) return;
      const next = await closeRound(view.session_id, lang);
      setView(next);
      setReading(next.rounds.filter((r) => r.status === 'closed').length - 1);
    }, 'simStakeholders.closeError');

  if (!view) {
    return (
      <div>
        <button type="button" onClick={begin} disabled={busy}
          className="rounded bg-primary px-4 py-2 text-primary-foreground focus-ring disabled:opacity-50">
          {t('simStakeholders.start')}
        </button>
        {error && <p role="alert" className="mt-2">{error}</p>}
      </div>
    );
  }

  const done = view.status === 'completed';
  const card = reading !== null ? view.rounds[reading]?.report_card ?? null : null;
  const cur = view.current;
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold">{view.title}</h1>
      <p>{view.intro}</p>
      <RoundsBar rounds={view.rounds} plan={view.plan} />
      {error && <p role="alert">{error}</p>}
      {card ? (
        <ReportCard card={card} last={done} onContinue={() => {
          setReading(null);
          if (done) setDebrief(true);
        }} />
      ) : done && debrief ? (
        <StakeholderDebrief sessionId={view.session_id} onAgain={begin} />
      ) : cur ? (
        <>
          <p className="text-sm">{t(`simStakeholders.rounds.${cur.kind}`, { n: cur.kind === 'practice' ? cur.number : cur.number - view.plan.practice })}</p>
          <StakeholdersPanel state={cur.state} log={cur.log} busy={busy} onTurn={turn} />
          <button type="button" onClick={close}
            disabled={busy || (cur.kind === 'scored' && cur.state.turns_left > 0)}
            className="rounded border px-4 py-2 focus-ring disabled:opacity-50">
            {cur.kind === 'practice' ? t('simStakeholders.endPractice') : t('simStakeholders.finishRound')}
          </button>
        </>
      ) : null}
    </div>
  );
}
