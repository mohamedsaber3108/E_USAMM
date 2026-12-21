import client from './client';

// P28-14 Strategy Studio (learner). 404 while STRATEGY_STUDIO_ENABLED is off.

export type Bilingual = { en: string; ar: string };

export interface StudioField {
  key: string;
  type: 'text' | 'items' | 'rated';
  label: Bilingual;
  help: Bilingual;
  min_items: number;
  min_words: number;
  needs_number: boolean;
}

export interface StudioDef {
  kind: string;
  title: Bilingual;
  summary: Bilingual;
  evidence_label: Bilingual;
  fields: StudioField[];
  rubric: { id: string; label: Bilingual; weight: number }[];
}

export type ItemRow = { point: string; evidence: string };
export type Rated = { rating: number | null; evidence: string };
export type Answers = Record<string, string | ItemRow[] | Rated>;

export interface StudioAttempt {
  id: number;
  kind: string;
  language: 'en' | 'ar';
  status: 'needs_work' | 'evaluated' | 'ai_unavailable';
  score: number | null;
  answers: Answers;
  precheck: { field: string; code: string; en: string; ar: string }[];
  feedback: {
    criteria?: { id: string; score: number; comment: string }[];
    generic_points?: string[];
    strengths?: string[];
    improvements?: string[];
    next_step?: string;
    message?: Bilingual;
  };
  created_at: string;
}

export const strategyStudioApi = {
  list: () => client.get<{ results: StudioDef[] }>('/strategy-studio/studios/'),
  evaluate: (kind: string, answers: Answers, language: 'en' | 'ar') =>
    client.post<StudioAttempt>(`/strategy-studio/studios/${kind}/evaluate/`, { answers, language }),
  attempts: (kind?: string) =>
    client.get<{ results: StudioAttempt[] }>('/strategy-studio/attempts/', { params: kind ? { kind } : {} }),
};
