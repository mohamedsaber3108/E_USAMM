import client from './client';

// WG-1 (P19-A7): grader queue calls under /programs/admin/. Every call answers 404 while
// PROGRAMS_ASSIGNMENTS_ENABLED is off, and 403 to a user with no grading role on the cohort.

export interface RubricCriterion {
  key: string;
  title_en: string;
  title_ar?: string;
  max_points: number;
}

export interface GradingAssignment {
  id: number;
  title_en: string;
  title_ar: string;
  max_points: number;
  rubric: RubricCriterion[] | null;
}

export interface QueueGrade {
  points: string | number | null;
  final_points: string | number | null;
  rubric_scores: Record<string, number | string>;
  feedback: string;
  status: string;
  released_at: string | null;
}

export interface QueueItem {
  id: number;
  assignment: number;
  user: number;
  user_email: string;
  attempt: number;
  text: string;
  link_url: string;
  has_file: boolean;
  original_name: string;
  file_size: number | null;
  is_late: boolean;
  submitted_at: string;
  claimed_by: number | null;
  claimed_at: string | null;
  ai_use_declaration: string;
  grade: QueueGrade | null;
}

export interface GradeBody {
  points?: number;
  rubric_scores?: Record<string, number>;
  feedback: string;
  release: boolean;
}

export const programGradingApi = {
  queue: (cohort: number) =>
    client.get<{ results: QueueItem[] }>(`/programs/admin/cohorts/${cohort}/grading-queue/`),
  assignments: (cohort: number) =>
    client.get<{ results: GradingAssignment[] }>(`/programs/admin/cohorts/${cohort}/assignments/`),
  claim: (cohort: number, id: number) =>
    client.post<QueueItem>(`/programs/admin/cohorts/${cohort}/submissions/${id}/claim/`, {}),
  grade: (cohort: number, id: number, body: GradeBody) =>
    client.post<QueueItem>(`/programs/admin/cohorts/${cohort}/submissions/${id}/grade/`, body),
};

/** Server errors carry detail_en and detail_ar (or a plain detail). */
export function gradingErrorText(e: unknown, isAr: boolean, fallback: string): string {
  const d = (e as { response?: { data?: { detail?: string; detail_en?: string; detail_ar?: string } } })?.response?.data;
  return (isAr ? d?.detail_ar : d?.detail_en) || d?.detail || fallback;
}
