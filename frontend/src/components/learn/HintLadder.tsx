import { useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Button } from '@/components/ui/button';
import { hintsApi, type HintStep } from '@/api/p27/hints';

interface Props {
  slug: string;
  cardId: number;
  /** Server flag HINT_LADDERS_ENABLED (from the outline). Off: nothing is drawn and nothing is called. */
  enabled: boolean;
  /** The card is answered or sending: steps already shown stay, the button goes. */
  disabled?: boolean;
  /** Tells the player how many steps the learner opened (display only; the server counts for grading). */
  onCount?: (count: number) => void;
  /** Steps the server already counted as opened (after a reload). Listed open, in order, without a new request. */
  initial?: HintStep[];
}

type Failure = 'locked' | 'busy' | 'failed' | null;

function status(err: unknown): number | undefined {
  return (err as { response?: { status?: number } })?.response?.status;
}

/**
 * P27-04b: asks for one hint at a time. Steps arrive in order from the server and are listed in order.
 * Keyboard: one real button; after a step arrives focus moves to it so a screen reader reads it.
 * Motion: none. Text follows the page language and says so when the Arabic text is the English fallback.
 */
export default function HintLadder({ slug, cardId, enabled, disabled, onCount, initial }: Props) {
  const { t, i18n } = useTranslation();
  const [steps, setSteps] = useState<HintStep[]>([]);
  const [busy, setBusy] = useState(false);
  const [none, setNone] = useState(false); // 404: no approved hints on this card
  const [failure, setFailure] = useState<Failure>(null);
  const lastRef = useRef<HTMLLIElement>(null);
  const shown = useRef(0);
  const arabic = (i18n?.language ?? 'en').startsWith('ar');

  // Reload: open every step the server already counted, not only the last one. No focus move for these.
  useEffect(() => {
    if (initial && initial.length > 0 && steps.length === 0) {
      shown.current = initial.length;
      setSteps(initial);
      onCount?.(initial.length);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- runs when the server list arrives, once per card
  }, [initial]);

  useEffect(() => {
    if (steps.length > shown.current) lastRef.current?.focus(); // only when a new step arrived
    shown.current = steps.length;
  }, [steps.length]);

  if (!enabled || none) return null;
  const done = steps.length > 0 && steps[steps.length - 1].last;

  const ask = async () => {
    if (busy) return;
    setBusy(true);
    setFailure(null);
    try {
      const res = await hintsApi.next(slug, cardId);
      const step = res.data;
      // The server may serve the last step again after the ladder ends: do not list it twice.
      const next = steps.some(p => p.level === step.level) ? steps : [...steps, step];
      setSteps(next);
      onCount?.(next.length);
    } catch (err) {
      const s = status(err);
      if (s === 404) setNone(true);
      else setFailure(s === 423 ? 'locked' : s === 429 ? 'busy' : 'failed');
    } finally {
      setBusy(false);
    }
  };

  // Not built: a "misconception detour" after the last step. The backend has no field for it yet
  // (no per-card misconception link in the hint reply), so nothing is drawn here.
  const label = steps.length === 0 ? t('p27Hints.show') : t('p27Hints.next');
  return (
    <section aria-labelledby={`hint-title-${cardId}`} data-testid="hint-ladder" className="space-y-2 text-sm">
      <h3 id={`hint-title-${cardId}`} className="font-semibold">{t('p27Hints.title')}</h3>
      {steps.length > 0 && (
        <ol className="space-y-2 ps-5 list-decimal">
          {steps.map((s, i) => {
            const useAr = arabic && !s.text_ar_is_fallback && s.text_ar !== '';
            const body = useAr ? s.text_ar : s.text;
            return (
              <li
                key={s.level}
                ref={i === steps.length - 1 ? lastRef : undefined}
                tabIndex={-1}
                className="rounded border border-teal-300 bg-teal-50 dark:bg-teal-900/30 p-2 outline-none focus-visible:ring-2 focus-visible:ring-teal-700"
              >
                <strong className="block">
                  {s.kind === 'worked_step' ? t('p27Hints.worked') : t('p27Hints.step', { n: s.level, of: s.of })}
                </strong>
                <span lang={useAr ? 'ar' : 'en'} dir={useAr ? 'rtl' : 'ltr'}>{body}</span>
                {arabic && !useAr && <em className="block text-xs">{t('p27Hints.englishOnly')}</em>}
              </li>
            );
          })}
        </ol>
      )}
      <div role="status" className="text-xs">
        {failure && t(`p27Hints.${failure}`)}
        {done && !failure && t('p27Hints.allShown')}
      </div>
      {!disabled && !done && (
        <Button type="button" variant="outline" className="min-h-11" disabled={busy} aria-busy={busy} onClick={() => void ask()}>
          {busy ? t('p27Hints.loading') : label}
        </Button>
      )}
    </section>
  );
}
