import client from './client';
import type { JourneyCardPublic } from './index';

export interface DeckSettingsPublic {
  target_minutes: number;
  target_card_count: number;
  density: string;
  interaction_level: string;
  languages: string[];
}

/** Learner read (self-study). No speaker notes. */
export interface DeckStudy {
  id: number;
  title: string;
  title_ar: string;
  settings: DeckSettingsPublic | null;
  cards: JourneyCardPublic[];
}

export type PresenterCard = JourneyCardPublic & { speaker_notes: string; speaker_notes_ar: string };

/** Presenter and console payload. Only the deck owner or staff can load it. */
export interface DeckPresent {
  id: number;
  title: string;
  title_ar: string;
  status: 'draft' | 'published';
  settings: DeckSettingsPublic | null;
  cards: PresenterCard[];
}

export const decksApi = {
  study: (id: number) => client.get<DeckStudy>(`/decks/${id}/`),
  present: (id: number) => client.get<DeckPresent>(`/decks/${id}/present/`),
};
