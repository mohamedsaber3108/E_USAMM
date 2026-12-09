import { useTranslation } from 'react-i18next';
import type { ReportCard as Card, RoundRow } from './stakeholdersApi';

// Round steps: practice rounds first, then scored rounds.
export function RoundsBar({ rounds, plan }: { rounds: RoundRow[]; plan: { practice: number; scored: number } }) {
  const { t } = useTranslation();
  const total = plan.practice + plan.scored;
  return (
    <ol aria-label={t('simStakeholders.rounds.label')} className="flex flex-wrap gap-2" data-testid="sh-rounds">
      {Array.from({ length: total }, (_, i) => {
        const n = i + 1;
        const row = rounds.find((r) => r.number === n);
        const kind = n <= plan.practice ? 'practice' : 'scored';
        const state = !row ? 'later' : row.status;
        return (
          <li key={n} aria-current={state === 'open' ? 'step' : undefined}
            className={`rounded border px-3 py-1 text-sm ${state === 'open' ? 'border-primary font-bold' : ''}`}>
            {t(`simStakeholders.rounds.${kind}`, { n: kind === 'practice' ? n : n - plan.practice })}
            {' · '}
            {t(`simStakeholders.rounds.state.${state}`)}
            {row?.status === 'closed' && row.score !== null && <> · <bdi dir="ltr">{row.score}</bdi></>}
          </li>
        );
      })}
    </ol>
  );
}

// The end-of-round report card. Built by the server from the round's own turns.
export function ReportCard({ card, onContinue, last }: { card: Card; onContinue?: () => void; last: boolean }) {
  const { t } = useTranslation();
  const name = (id: string) => card.stakeholders.find((s) => s.id === id)?.name ?? id;
  return (
    <section aria-labelledby="sh-card-title" className="rounded-2xl border p-4" data-testid="sh-report-card">
      <h2 id="sh-card-title" className="text-lg font-bold">
        {t('simStakeholders.card.title', { n: card.round })}
      </h2>
      {!card.counts && <p className="text-sm">{t('simStakeholders.card.practiceNote')}</p>}
      <p className="mt-1">
        {t('simStakeholders.card.score')}: <bdi dir="ltr">{card.score}</bdi> ·{' '}
        {card.won ? t('simStakeholders.card.won') : t('simStakeholders.card.notWon')}
      </p>
      <p className="text-sm">
        {t('simStakeholders.card.turns', { n: card.turns, total: card.turns_total })}
        {card.pressure_turns > 0 && <> · {t('simStakeholders.card.pressure', { n: card.pressure_turns })}</>}
      </p>
      <ul className="mt-2 space-y-1">
        {card.stakeholders.map((s) => (
          <li key={s.id}>
            {s.name}: {t('simStakeholders.card.trustRange', { from: s.start, to: s.end })}
          </li>
        ))}
      </ul>
      {card.best_move && (
        <p className="mt-2 text-sm">
          {t('simStakeholders.card.best', {
            n: card.best_move.tick, name: name(card.best_move.stakeholder),
            approach: t(`simStakeholders.approach.${card.best_move.approach}`),
          })}
        </p>
      )}
      {card.worst_move && (
        <p className="text-sm">
          {t('simStakeholders.card.worst', {
            n: card.worst_move.tick, name: name(card.worst_move.stakeholder),
            approach: t(`simStakeholders.approach.${card.worst_move.approach}`),
          })}
        </p>
      )}
      {onContinue && (
        <button type="button" onClick={onContinue}
          className="mt-3 rounded bg-primary px-4 py-2 text-primary-foreground focus-ring">
          {last ? t('simStakeholders.card.seeDebrief') : t('simStakeholders.card.next')}
        </button>
      )}
    </section>
  );
}
