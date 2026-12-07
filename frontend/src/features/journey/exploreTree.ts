import type { JourneyCardRef, JourneyOutline } from '@/api';

/** State of one card in the explore map. "next" is the card the guided path wants next. */
export type ExploreCardState = 'done' | 'current' | 'next' | 'open' | 'locked';

export interface ExploreCard {
  id: number;
  title: string;
  cardType: JourneyCardRef['card_type'];
  lessonId: number;
  state: ExploreCardState;
}

export interface ExploreLesson {
  id: number;
  title: string;
  status: string;
  lockedReason: string | null;
  mastery: number;
  minutes: number | null;
  summary: string;
  summaryAr: string;
  objectives: { text: string; textAr: string; bloom: string }[];
  cards: ExploreCard[];
}

export interface ExploreModule {
  id: number;
  title: string;
  lessons: ExploreLesson[];
}

/**
 * Build the module > lesson > card tree from the outline. Pure: no requests.
 * A card is locked when its lesson is locked (the server rule from unlock_policy);
 * the server still decides on open, so a staff member can open a card drawn locked.
 */
export function buildExploreTree(outline: JourneyOutline, currentCardId: number | null | undefined): ExploreModule[] {
  return outline.modules.map(m => ({
    id: m.id,
    title: m.title,
    lessons: m.lessons.map(lesson => ({
      id: lesson.id,
      title: lesson.title,
      status: lesson.status,
      lockedReason: lesson.locked_reason,
      mastery: lesson.mastery ?? 0,
      minutes: lesson.estimated_min ?? null,
      summary: lesson.summary ?? '',
      summaryAr: lesson.summary_ar ?? '',
      objectives: (lesson.objectives ?? []).map(o => ({ text: o.text, textAr: o.text_ar, bloom: o.bloom_level })),
      cards: lesson.cards.map(card => {
        let state: ExploreCardState = 'open';
        if (card.id === currentCardId) state = 'current';
        else if (lesson.status === 'locked') state = 'locked';
        else if (card.completed) state = 'done';
        else if (card.id === outline.next_card_id) state = 'next';
        return { id: card.id, title: card.title, cardType: card.card_type, lessonId: lesson.id, state };
      }),
    })),
  }));
}

/** Every card in guided order (module, lesson, card), for next and back. */
export function flatCards(tree: ExploreModule[]): ExploreCard[] {
  return tree.flatMap(m => m.lessons.flatMap(l => l.cards));
}

/** The card before and after `id` in guided order. A locked neighbour is returned as null. */
export function neighbours(tree: ExploreModule[], id: number | null | undefined): { prev: ExploreCard | null; next: ExploreCard | null } {
  const all = flatCards(tree);
  const i = all.findIndex(c => c.id === id);
  if (i < 0) return { prev: null, next: null };
  const open = (c: ExploreCard | undefined) => (c && c.state !== 'locked' ? c : null);
  return { prev: open(all[i - 1]), next: open(all[i + 1]) };
}

/** True when the learner is looking at a card that is not the guided next card. */
export function isOffPath(outline: JourneyOutline | null, currentCardId: number | null | undefined): boolean {
  return !!outline && outline.next_card_id != null && currentCardId !== outline.next_card_id;
}
