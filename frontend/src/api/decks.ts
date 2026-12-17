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

/** What a phone gets from the 2 s poll (RQ-065). No notes, no answer key, no names. */
export interface LiveState {
  id: number;
  status: 'open' | 'paused' | 'ended';
  index: number;
  total: number;
  version: number;
  poll_ms: number;
  changed: boolean;
  // Only when changed is true:
  number?: number;
  title?: string;
  title_ar?: string;
  card?: JourneyCardPublic | null;
  my_choice?: number | null;
  approved_texts?: { id: number; text: string }[];
}

export type LiveAnswer = { card: number; kind: 'choice'; choice: number } | { card: number; kind: 'text'; text: string };

export const liveApi = {
  join: (code: string) => client.post<{ session: number; number: number }>('/decks/live/join/', { code }),
  poll: (sid: number, since?: number) =>
    client.get<LiveState>(`/decks/live/${sid}/poll/`, { params: since === undefined ? {} : { since } }),
  respond: (sid: number, body: LiveAnswer) => client.post<{ id: number; status: string }>(`/decks/live/${sid}/respond/`, body),
};

/** One row of the admin deck list (E6). */
export interface AdminDeckRow {
  id: number;
  title: string;
  title_ar: string;
  status: 'draft' | 'published';
  ai_generated: boolean;
  approved_at: string | null;
  program: number | null;
  program_title: string | null;
  program_title_ar: string | null;
  course_title: string | null;
  card_count: number;
  updated_at: string;
}

export interface AdminDeckFilters {
  status?: 'draft' | 'published';
  q?: string;
  ai_generated?: '1';
}

export const adminDecksApi = {
  list: (params: AdminDeckFilters) => client.get<AdminDeckRow[]>('/decks/admin/decks/', { params }),
  approve: (id: number) => client.post(`/decks/admin/decks/${id}/approve/`),
  setStatus: (id: number, status: 'draft' | 'published') => client.patch(`/decks/admin/decks/${id}/`, { status }),
};

export const decksApi = {
  study: (id: number) => client.get<DeckStudy>(`/decks/${id}/`),
  present: (id: number) => client.get<DeckPresent>(`/decks/${id}/present/`),
};
