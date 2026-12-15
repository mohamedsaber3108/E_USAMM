import client from './client';

export interface PathItem {
  id: number;
  kind: 'slides' | 'reading' | 'video' | 'link' | 'file' | 'deck';
  title: string;
  description: string;
  url: string;
  order: number;
  deck_id?: number;
}

export interface PathSession {
  id: number;
  order: number;
  title: string;
  starts_at: string | null;
  mode: string;
}

export interface LearnerPath {
  cohort: { id: number; name: string };
  items: PathItem[];
  sessions: PathSession[];
  /** True when live classes are switched on (RQ-065). */
  live_enabled?: boolean;
}

export interface TeachMaterial {
  id: number;
  kind: PathItem['kind'];
  title_en: string;
  title_ar: string;
  url: string;
  order: number;
  visibility: string;
  released: boolean;
  deck: null | { id: number; title: string; title_ar: string; status: 'draft' | 'published'; ai_generated: boolean; approved: boolean };
}

export interface TeachData {
  cohort: { id: number; name: string; program: string };
  decks_enabled: boolean;
  materials: TeachMaterial[];
  sessions: {
    id: number; order: number; title_en: string; title_ar: string; starts_at: string | null; mode: string;
    is_published: boolean; is_cancelled: boolean;
  }[];
}

// Both answer 404 while PROGRAMS_LEARNER_PATH_ENABLED is off.
export const programPathApi = {
  path: (slug: string, cohortId: number, lang: string) =>
    client.get<LearnerPath>(`/programs/${encodeURIComponent(slug)}/cohorts/${cohortId}/path/`, { params: { lang } }),
  teach: (cohortId: number) => client.get<TeachData>(`/programs/admin/cohorts/${cohortId}/teach/`),
};
