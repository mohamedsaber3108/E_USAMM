// EDU-FE-03 part 2: motion values shared by components (same numbers as styles/motion-tokens.json).
import tokens from "@/styles/motion-tokens.json";

/** Hover/press duration in seconds for framer-motion (token duration.hover, 160 ms). */
export const HOVER_SECONDS = parseFloat(String(tokens.duration.hover)) / 1000;

/** Button scale on hover or tap: none while inactive or when the person asked for reduced motion. */
export function pressScale(kind: "hover" | "tap", reduceMotion: boolean | null, inactive?: boolean): number {
  if (reduceMotion || inactive) return 1;
  return kind === "hover" ? 1.02 : 0.98;
}
