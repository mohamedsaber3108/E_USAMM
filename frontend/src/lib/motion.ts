/**
 * Drop-in `motion` that stops infinite (repeat: Infinity) animations when the
 * user prefers reduced motion, or when a LoopPauseContext provider says paused.
 * Framer's own "user" mode only stops transform/layout, so opacity/colour/path
 * loops would still run. Looping elements show their first keyframe instead.
 * Finite animations are not touched.
 *
 * Import `motion` from '@/lib/motion' in components that loop.
 * shortcut: only props.transition and variants are inspected, not a transition nested
 * inside `animate`; upgrade if a component needs that.
 */
import { createContext, createElement, forwardRef, useContext } from 'react';
import type { ComponentType } from 'react';
import { motion as framerMotion } from 'framer-motion';
import { useReducedMotion } from './motionData';

export const LoopPauseContext = createContext(false);

type Rec = Record<string, unknown>;

const isLoop = (t: unknown): boolean => !!t && (t as Rec).repeat === Infinity;

/** Replace each keyframe array with its first value. */
export function staticValues(animate: unknown): unknown {
  if (!animate || typeof animate !== 'object' || Array.isArray(animate)) return animate;
  return Object.fromEntries(
    Object.entries(animate as Rec)
      .filter(([k]) => k !== 'transition')
      .map(([k, v]) => [k, Array.isArray(v) ? v[0] : v]),
  );
}

function calmVariant(v: unknown): unknown {
  if (!v || typeof v !== 'object' || !isLoop((v as Rec).transition)) return v;
  return { ...(staticValues(v) as Rec), transition: { duration: 0 } };
}

export function calmVariants(variants: unknown): unknown {
  if (!variants || typeof variants !== 'object') return variants;
  return Object.fromEntries(
    Object.entries(variants as Rec).map(([k, v]) => [
      k,
      typeof v === 'function' ? (...a: unknown[]) => calmVariant((v as (...x: unknown[]) => unknown)(...a)) : calmVariant(v),
    ]),
  );
}

function calm(Base: ComponentType<Rec>) {
  const Calm = forwardRef<unknown, Rec>((props, ref) => {
    const reduce = useReducedMotion();
    const paused = useContext(LoopPauseContext);
    let next = props;
    if (reduce || paused) {
      if (isLoop(props.transition)) {
        next = { ...next, animate: staticValues(props.animate), transition: { ...(props.transition as Rec), repeat: 0, duration: 0 } };
      }
      if (props.variants) next = { ...next, variants: calmVariants(props.variants) };
    }
    return createElement(Base, { ...next, ref });
  });
  return Calm;
}

const cache = new Map<string, unknown>();

export const motion = new Proxy(framerMotion, {
  get(target, key) {
    const base = (target as unknown as Rec)[key as string];
    // Only wrap tag components (objects); leave `create` and other helpers alone.
    if (typeof key !== 'string' || !base || typeof base !== 'object') return base;
    if (!cache.has(key)) cache.set(key, calm(base as unknown as ComponentType<Rec>));
    return cache.get(key);
  },
}) as typeof framerMotion;
