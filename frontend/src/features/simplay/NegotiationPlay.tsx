import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { NegotiationState, NegotiationView, Offer } from './kindsApi';

interface Props {
  view: NegotiationView;
  state: NegotiationState;
  busy: boolean;
  onOffer: (offer: Offer) => void;
  onAccept: () => void;
  onWalk: () => void;
}

// Sliders for your offer, the counterparty's standing offer, and the three moves: offer, accept, walk away.
export default function NegotiationPlay({ view, state, busy, onOffer, onAccept, onWalk }: Props) {
  const { t } = useTranslation();
  const [offer, setOffer] = useState<Offer>(() =>
    Object.fromEntries(view.issues.map((i) => [i.id, i.max])));
  const nameOf = (id: string) => view.issues.find((i) => i.id === id)?.name ?? id;
  const unitOf = (id: string) => view.issues.find((i) => i.id === id)?.unit ?? '';
  const set = (id: string, raw: string, min: number, max: number) => {
    const n = Number(raw);
    setOffer((o) => ({ ...o, [id]: Number.isFinite(n) ? Math.min(max, Math.max(min, n)) : min }));
  };

  return (
    <section aria-labelledby="kind-nego" data-testid="kind-nego">
      <h2 id="kind-nego" className="text-lg font-bold">
        {view.role} · {view.counterparty}
      </h2>
      <p className="text-sm" data-testid="kind-nego-round">
        {t('simKinds.nego.round', { round: Math.min(state.round + 1, state.rounds_total), total: state.rounds_total })}
      </p>
      <p className="text-sm text-muted-foreground">{t('simKinds.nego.hint')}</p>

      <div className="mt-3 rounded-2xl border border-border/60 bg-card p-4" data-testid="kind-nego-standing">
        <h3 className="font-semibold">{t('simKinds.nego.theirOffer')}</h3>
        <dl className="mt-1 grid grid-cols-2 gap-x-4 text-sm">
          {view.issues.map((i) => (
            <div key={i.id} className="contents">
              <dt>{i.name}</dt>
              <dd><bdi dir="ltr">{state.standing[i.id]}</bdi> {i.unit}</dd>
            </div>
          ))}
        </dl>
        <p className="mt-2 text-sm font-medium">{t('simKinds.nego.value', { value: state.standing_value })}</p>
      </div>

      <fieldset className="mt-4" disabled={busy}>
        <legend className="font-semibold">{t('simKinds.nego.yourOffer')}</legend>
        <ul className="mt-2 grid gap-3 md:grid-cols-2">
          {view.issues.map((i) => (
            <li key={i.id} className="rounded-2xl border border-border/60 bg-card p-4">
              <label htmlFor={`nego-${i.id}`} className="font-bold">{i.name}</label>
              <p className="text-sm text-muted-foreground">
                {t('simKinds.nego.range', { min: i.min, max: i.max, unit: i.unit })} · {t('simKinds.nego.importance', { n: i.importance })}
              </p>
              <div className="mt-2 flex items-center gap-3">
                <input id={`nego-${i.id}`} type="range" min={i.min} max={i.max} step={(i.max - i.min) / 100}
                  value={offer[i.id]} aria-label={i.name} onChange={(e) => set(i.id, e.target.value, i.min, i.max)}
                  className="w-full" />
                <input type="number" min={i.min} max={i.max} step="any" value={offer[i.id]}
                  aria-label={i.name} data-testid={`nego-num-${i.id}`}
                  onChange={(e) => set(i.id, e.target.value, i.min, i.max)}
                  className="w-24 rounded border bg-background p-1" />
              </div>
            </li>
          ))}
        </ul>
      </fieldset>

      <div className="mt-4 flex flex-wrap gap-2">
        <button type="button" disabled={busy} onClick={() => onOffer(offer)}
          className="rounded bg-primary px-4 py-2 text-primary-foreground focus-ring disabled:opacity-50">
          {t('simKinds.nego.send')}
        </button>
        <button type="button" disabled={busy} onClick={onAccept}
          className="rounded border px-4 py-2 focus-ring disabled:opacity-50">
          {t('simKinds.nego.accept')}
        </button>
        <button type="button" disabled={busy} onClick={onWalk}
          className="rounded border px-4 py-2 focus-ring disabled:opacity-50">
          {t('simKinds.nego.walk')}
        </button>
      </div>

      {state.history.length > 0 && (
        <>
          <h3 className="mt-4 font-semibold">{t('simKinds.nego.history')}</h3>
          <ol className="mt-1 space-y-1" aria-live="polite" data-testid="kind-nego-history">
            {state.history.map((h, n) => (
              <li key={n} className="rounded border p-2 text-sm">
                <span className="font-medium">{h.by === 'you' ? t('simKinds.nego.you') : t('simKinds.nego.them')}: </span>
                {Object.entries(h.offer).map(([id, v], k) => (
                  <span key={id}>{k > 0 ? ' · ' : ''}{nameOf(id)} <bdi dir="ltr">{v}</bdi> {unitOf(id)}</span>
                ))}
              </li>
            ))}
          </ol>
        </>
      )}
    </section>
  );
}
