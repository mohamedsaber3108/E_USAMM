// Motion values shared by components (same numbers as styles/motion-tokens.json and motion-tokens.css).
import tokens from "@/styles/motion-tokens.json";
import { bezier } from "./pageTransition";

const toMs = (v: string) => parseFloat(v);

/** Durations in milliseconds, by token name. */
export const DURATIONS_MS = Object.fromEntries(
  Object.entries(tokens.duration).map(([k, v]) => [k, toMs(v)]),
) as Record<keyof typeof tokens.duration, number>;

/** Easing curves as CSS cubic-bezier strings. */
export const EASINGS = tokens.easing;

/** Cubic-bezier control points for framer-motion, parsed from EASINGS. */
export const EASING_POINTS = Object.fromEntries(
  Object.entries(tokens.easing).map(([k, v]) => [k, bezier(v)]),
) as Record<keyof typeof tokens.easing, [number, number, number, number]>;

/** Distance steps (px strings, plus the dialog start scale). */
export const DISTANCES = tokens.distance;

/** One spring preset for framer-motion. */
export const SPRING = { type: "spring", ...tokens.spring } as const;

/** Duration used for every token while the person asked for reduced motion. */
export const REDUCED_MOTION_MS = toMs(tokens.reducedMotion.duration);

/** Hover/press duration in seconds for framer-motion (token duration.hover, 160 ms). */
export const HOVER_SECONDS = DURATIONS_MS.hover / 1000;

/** Button scale on hover or tap: none while inactive or when the person asked for reduced motion. */
export function pressScale(kind: "hover" | "tap", reduceMotion: boolean | null, inactive?: boolean): number {
  if (reduceMotion || inactive) return 1;
  return kind === "hover" ? 1.02 : 0.98;
}
