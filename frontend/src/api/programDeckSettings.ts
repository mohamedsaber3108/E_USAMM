import client from './client';

// E1 (P21-A1-T4): lecture deck defaults of one program. Staff with programs.program.configure only.
// 403 without the code, 404 while DECKS_ENABLED is off.

export type DeckDensity = 'light' | 'standard' | 'dense';
export type DeckInteraction = 'low' | 'medium' | 'high';

export interface ProgramDeckSettings {
  lectures_count: number;
  lecture_minutes: number;
  cards_per_lecture: number;
  density: DeckDensity;
  interaction_level: DeckInteraction;
  languages: string[];
}

const url = (programId: number) => `/decks/admin/programs/${programId}/deck-settings/`;

export const programDeckSettingsApi = {
  get: (programId: number) => client.get<ProgramDeckSettings>(url(programId)),
  save: (programId: number, body: ProgramDeckSettings) => client.put<ProgramDeckSettings>(url(programId), body),
};
