import client from '../client';
import type { JourneyOutline } from '../index';

/**
 * P27-04b: hint ladder client. Shapes copied from backend/api/courses/views_hints.py (JourneyHintView).
 * The reply also carries a "variant" field for the server's own use; it is not typed here and never shown.
 */
export interface HintStep {
  card_id: number;
  /** 1-based level the server served; it counts the level, the client never sends one. */
  level: number;
  /** Length of the ladder for this card. */
  of: number;
  kind: 'hint' | 'worked_step';
  text: string;
  text_ar: string;
  /** True when text_ar is empty on the server and text_ar holds the English text. */
  text_ar_is_fallback: boolean;
  last: boolean;
}

/** The outline carries the server flag HINT_LADDERS_ENABLED as `hint_ladders` (absent or false: no hint UI). */
export type HintOutline = JourneyOutline & { hint_ladders?: boolean };

export const hintsEnabled = (outline: JourneyOutline | null | undefined): boolean =>
  (outline as HintOutline | null | undefined)?.hint_ladders === true;

export const hintsApi = {
  /** POST with an empty body: the server serves the next step only. 404 = flag off or no approved hints. */
  next: (slug: string, cardId: number) =>
    client.post<HintStep>(`/courses/${slug}/journey/card/${cardId}/hint/`, {}),
};
