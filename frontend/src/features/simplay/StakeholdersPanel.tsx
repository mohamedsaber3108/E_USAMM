import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { APPROACHES, type Approach, type PanelState, type TurnEntry } from './stakeholdersApi';

interface Props {
  state: PanelState;
  log: TurnEntry[];
  busy: boolean;
  onTurn: (stakeholder: string, approach: Approach, message: string) => void;
}

// Trust meters and the turn controls. Numbers shown here are the server's public state only.
export default function StakeholdersPanel({ state, log, busy, onTurn }: Props) {
  const { t } = useTranslation();
  const [approach, setApproach] = useState<Approach>('listen');
  const [message, setMessage] = useState('');
  const over = state.turns_left <= 0;
  const nameOf = (id: string) => state.stakeholders.find((s) => s.id === id)?.name ?? id;

  return (
    <section aria-labelledby="sh-panel" data-testid="stakeholders-panel">
      <h2 id="sh-panel" className="text-lg font-bold">{t('simStakeholders.panel.title')}</h2>
      <p className="text-sm" data-testid="sh-turns-left">
        {t('simStakeholders.panel.turnsLeft', { left: state.turns_left, total: state.turns_total })}
      </p>

      <fieldset className="mt-3" disabled={busy || over}>
        <legend className="font-semibold">{t('simStakeholders.panel.approachLegend')}</legend>
        <div className="mt-1 grid gap-2 sm:grid-cols-2">
          {APPROACHES.map((a) => (
            <label key={a} className="flex items-start gap-2 rounded border p-2">
              <input type="radio" name="sh-approach" value={a} checked={approach === a}
                onChange={() => setApproach(a)} />
              <span>
                <span className="font-medium">{t(`simStakeholders.approach.${a}`)}</span>
                <span className="block text-sm text-muted-foreground">{t(`simStakeholders.approachHint.${a}`)}</span>
              </span>
            </label>
          ))}
        </div>
        <label className="mt-3 block">
          <span className="text-sm font-medium">{t('simStakeholders.panel.messageLabel')}</span>
          <input type="text" value={message} maxLength={300} onChange={(e) => setMessage(e.target.value)}
            placeholder={t('simStakeholders.panel.messagePlaceholder')}
            className="mt-1 w-full rounded border bg-background p-2" />
        </label>
      </fieldset>

      <ul className="mt-4 grid gap-3 md:grid-cols-3">
        {state.stakeholders.map((s) => (
          <li key={s.id} className="rounded-2xl border border-border/60 bg-card p-4" data-testid={`sh-card-${s.id}`}>
            <h3 className="font-bold">{s.name}</h3>
            <p className="text-sm text-muted-foreground">{s.role}</p>
            <div role="meter" aria-valuemin={0} aria-valuemax={100} aria-valuenow={s.trust}
              aria-label={t('simStakeholders.panel.trustOf', { name: s.name })}
              className="mt-2 h-3 w-full overflow-hidden rounded bg-muted">
              <div className="h-full bg-primary motion-safe:transition-[width] motion-safe:duration-300"
                style={{ width: `${s.trust}%` }} />
            </div>
            <p className="mt-1 text-sm">
              {t('simStakeholders.panel.trust')}: <bdi dir="ltr">{s.trust}</bdi> · {t(`simStakeholders.mood.${s.mood}`)}
            </p>
            <button type="button" disabled={busy || over}
              onClick={() => onTurn(s.id, approach, message.trim())}
              className="mt-2 rounded bg-primary px-3 py-2 text-primary-foreground focus-ring disabled:opacity-50">
              {t('simStakeholders.panel.talkTo', { name: s.name })}
            </button>
          </li>
        ))}
      </ul>

      <h3 className="mt-4 font-semibold">{t('simStakeholders.panel.logTitle')}</h3>
      <ol aria-live="polite" className="mt-1 space-y-2" data-testid="sh-log">
        {log.length === 0 && <li className="text-sm text-muted-foreground">{t('simStakeholders.panel.logEmpty')}</li>}
        {[...log].reverse().map((e) => (
          <li key={e.id} className="rounded border p-2">
            <p className="text-sm text-muted-foreground">
              {t('simStakeholders.panel.step', { n: e.tick })} · {nameOf(e.stakeholder)} · {t(`simStakeholders.approach.${e.approach}`)} · {t(`simStakeholders.reaction.${e.reaction}`)}
            </p>
            <p>{e.text}</p>
          </li>
        ))}
      </ol>
    </section>
  );
}
