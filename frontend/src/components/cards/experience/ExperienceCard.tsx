import { Suspense, useCallback, useEffect, useReducer, useRef, useState } from 'react';
import type { KeyboardEvent } from 'react';
import { useTranslation } from 'react-i18next';
import { useReducedMotion } from '@/lib/motionData';
import type { CardRenderer } from '../registry';
import type { CardRendererProps } from '../types';
import { getBlock } from './blocks';
import { experienceReducer, initialExperienceState, isLastBeat } from './experienceReducer';
import type { ExperiencePayload, Lang } from './types';

function readExperience(detail: CardRendererProps['detail']): ExperiencePayload | null {
  const exp = (detail as (CardRendererProps['detail'] & { experience?: ExperiencePayload }) | null)?.experience;
  return exp && Array.isArray(exp.spec?.beats) && exp.spec.beats.length > 0 && Array.isArray(exp.spec.elements) ? exp : null;
}

/**
 * Beat player for a card that has a published scene (P17 T10).
 * Back, Next, Replay, dots, keys (Left and Right swap in Arabic, Space = next), a per-card EN/AR toggle that keeps the beat.
 * Quiz and action cards keep their own answer controls below the scene, so the learner can still answer.
 */
function ExperienceBody(props: CardRendererProps & { Base: CardRenderer }) {
  const { Base, detail, cardType } = props;
  const { t, i18n } = useTranslation();
  const reduced = !!useReducedMotion();
  const exp = readExperience(detail);
  const total = exp?.spec.beats.length ?? 0;
  const [state, dispatch] = useReducer(experienceReducer, total, initialExperienceState);
  const [lang, setLang] = useState<Lang>(i18n.language === 'ar' ? 'ar' : 'en');

  // Tell the server each beat the learner has seen (T7). The server will not take the answer before all beats are done.
  const sent = useRef(new Set<number>());
  const [saveFailed, setSaveFailed] = useState(false);
  const cardId = detail?.id;
  const slug = props.slug;
  const send = useCallback((i: number) => {
    // No slug (a deck card shown outside a course journey): nothing to record.
    if (!slug || cardId == null || sent.current.has(i)) return;
    sent.current.add(i);
    // Loaded on use: the API client pulls in i18n, and the registry imports this file for every card type.
    import('@/api')
      .then(m => m.journeyApi.completeBeat(slug, cardId, i))
      .then(
        () => setSaveFailed(false),
        () => { sent.current.delete(i); setSaveFailed(true); },
      );
  }, [slug, cardId]);
  const hasScene = !!exp;
  useEffect(() => {
    if (hasScene) send(state.index);
  }, [hasScene, state.index, send]);
  const retry = () => { for (let i = 0; i <= state.furthest; i++) send(i); };

  if (!exp) return <Base {...props} />;
  const rtl = lang === 'ar';
  const Block = getBlock(exp.spec.beats[state.index].block);
  const last = isLastBeat(state);

  const onKeyDown = (e: KeyboardEvent<HTMLDivElement>) => {
    if (e.target !== e.currentTarget) return; // buttons keep their own keys
    const forward = rtl ? 'ArrowLeft' : 'ArrowRight';
    const backward = rtl ? 'ArrowRight' : 'ArrowLeft';
    if (e.key === forward || e.key === ' ') {
      e.preventDefault();
      dispatch({ type: 'next' });
    } else if (e.key === backward) {
      e.preventDefault();
      dispatch({ type: 'back' });
    }
  };

  const btn = 'min-h-11 min-w-11 px-3 border rounded-md text-sm disabled:opacity-50';
  return (
    <div className="space-y-4">
      <section
        aria-label={t('learn.experience.region')}
        tabIndex={0}
        dir={rtl ? 'rtl' : 'ltr'}
        lang={lang}
        onKeyDown={onKeyDown}
        className="border rounded-xl p-4 space-y-4 focus-visible:outline focus-visible:outline-2"
        data-testid="experience-card"
      >
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs text-muted-foreground" role="status" aria-live="polite" data-testid="beat-status">
            {t('learn.experience.beatOf', { n: state.index + 1, total })}
          </span>
          <div role="group" aria-label={t('learn.experience.language')} className="flex gap-1">
            {(['en', 'ar'] as const).map(l => (
              <button
                key={l}
                type="button"
                className={btn}
                aria-pressed={lang === l}
                lang={l}
                onClick={() => setLang(l)}
              >
                {t(`learn.experience.lang_${l}`)}
              </button>
            ))}
          </div>
        </div>

        <div key={state.index} className={reduced ? '' : 'motion-safe:animate-in motion-safe:fade-in motion-safe:duration-200'} data-testid="beat-stage">
          <Suspense fallback={<div role="status">{t('learn.loading')}</div>}>
            <Block spec={exp.spec} beatIndex={state.index} lang={lang} reducedMotion={reduced} />
          </Suspense>
        </div>

        <div className="flex items-center justify-between gap-2">
          <button type="button" className={btn} disabled={state.index === 0} onClick={() => dispatch({ type: 'back' })}>
            {t('learn.experience.back')}
          </button>
          <ol className="flex items-center" aria-label={t('learn.experience.dots')}>
            {exp.spec.beats.map((b, i) => (
              <li key={b.id}>
                <button
                  type="button"
                  className="min-h-11 min-w-11 inline-flex items-center justify-center"
                  aria-label={t('learn.experience.goTo', { n: i + 1 })}
                  aria-current={i === state.index ? 'step' : undefined}
                  disabled={i > state.furthest + 1}
                  onClick={() => dispatch({ type: 'goto', index: i })}
                >
                  <span aria-hidden="true" className={`block rounded-full h-2.5 w-2.5 border ${i === state.index ? 'bg-current' : ''}`} />
                </button>
              </li>
            ))}
          </ol>
          {last ? (
            <button type="button" className={btn} onClick={() => dispatch({ type: 'replay' })}>
              {t('learn.experience.replay')}
            </button>
          ) : (
            <button type="button" className={btn} onClick={() => dispatch({ type: 'next' })}>
              {t('learn.experience.next')}
            </button>
          )}
        </div>
        {saveFailed && (
          <div role="alert" className="text-sm flex items-center gap-2">
            <span>{t('learn.experience.saveFailed')}</span>
            <button type="button" className={btn} onClick={retry}>{t('learn.retry')}</button>
          </div>
        )}
      </section>
      {(cardType === 'quiz' || cardType === 'action') && <Base {...props} />}
    </div>
  );
}

const cache = new WeakMap<CardRenderer, CardRenderer>();

/**
 * Wrap a card renderer so a card with a published scene shows the beat player.
 * Cached per renderer, so the component identity is stable across renders (no remount).
 */
export function withExperience(Base: CardRenderer): CardRenderer {
  let wrapped = cache.get(Base);
  if (!wrapped) {
    wrapped = function ExperienceCard(props: CardRendererProps) {
      // key: a new card gets fresh beat state (index, furthest, replays, and any per-card refs).
      return <ExperienceBody key={props.detail?.id ?? 'none'} {...props} Base={Base} />;
    };
    cache.set(Base, wrapped);
  }
  return wrapped;
}
