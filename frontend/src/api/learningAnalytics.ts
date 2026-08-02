/**
 * Learning Analytics & Smart Nudges API
 */

import client from './client';

// ─── Types ───────────────────────────────────────────────────────────────

export interface UserLearningPattern {
  best_study_hour: number | null;
  best_study_day: number | null;
  average_session_minutes: number;
  total_study_minutes: number;
  study_sessions_count: number;
  learning_style: 'visual' | 'kinesthetic' | 'auditory' | 'reading' | 'unknown';
  completion_rate: number;
  average_quiz_score: number;
  consecutive_study_days: number;
  at_risk_of_dropout: boolean;
  burnout_risk: boolean;
  best_study_time_message: string | null;
  streak_at_risk: boolean;
  weak_skills: Record<string, number>;
}

export interface StudySession {
  id: number;
  course: number | null;
  course_title?: string;
  started_at: string;
  ended_at: string | null;
  duration_minutes: number;
  duration_human: string;
  cards_completed: number;
  quizzes_attempted: number;
  quizzes_passed: number;
  focus_score: number;
}

export interface SmartNudge {
  id: number;
  nudge_type:
    | 'study_reminder'
    | 'streak_risk'
    | 'exam_prep'
    | 'course_suggestion'
    | 'break_reminder'
    | 'weak_area'
    | 'achievement_close'
    | 'social_proof';
  title: string;
  title_ar: string;
  message: string;
  message_ar: string;
  expression: string;
  pose: string;
  cta_label: string;
  cta_label_ar: string;
  cta_url: string;
  priority: number;
  related_course_id: number | null;
  context_data: Record<string, any>;
  is_dismissed: boolean;
  is_actioned: boolean;
  is_active: boolean;
  created_at: string;
  expires_at: string | null;
}

export interface ActiveNudgesResponse {
  count: number;
  nudges: SmartNudge[];
}

export interface GenerateNudgesRequest {
  force_refresh?: boolean;
  limit?: number;
}

export interface GenerateNudgesResponse {
  nudges: SmartNudge[];
  generated: boolean;
  message: string;
}

export interface StartSessionRequest {
  course_id?: number;
}

export interface EndSessionRequest {
  session_id: number;
  cards_completed?: number;
  quizzes_attempted?: number;
  quizzes_passed?: number;
}

// ─── API Functions ───────────────────────────────────────────────────────

export const learningAnalyticsApi = {
  /**
   * Get user's learning pattern analytics
   */
  getPattern: () =>
    client.get<UserLearningPattern>('/ai-coach/analytics/'),

  /**
   * Get recent study sessions
   */
  getStudyHistory: (days: number = 7) =>
    client.get<StudySession[]>('/ai-coach/analytics/study-history/', {
      params: { days }
    }),

  /**
   * Start a new study session
   */
  startSession: (data: StartSessionRequest) =>
    client.post<StudySession>('/ai-coach/analytics/start-session/', data),

  /**
   * End current study session
   */
  endSession: (data: EndSessionRequest) =>
    client.post<StudySession>('/ai-coach/analytics/end-session/', data),
};

export const smartNudgeApi = {
  /**
   * Get active nudges for current user
   */
  getActive: () =>
    client.get<ActiveNudgesResponse>('/ai-coach/nudges/active/'),

  /**
   * Generate new smart nudges
   */
  generate: (data: GenerateNudgesRequest = {}) =>
    client.post<GenerateNudgesResponse>('/ai-coach/nudges/generate/', data),

  /**
   * Dismiss a nudge
   */
  dismiss: (nudgeId: number) =>
    client.post(`/ai-coach/nudges/${nudgeId}/dismiss/`),

  /**
   * Mark nudge as actioned (user clicked CTA)
   */
  actionTaken: (nudgeId: number) =>
    client.post(`/ai-coach/nudges/${nudgeId}/action_taken/`),

  /**
   * Get all nudges (paginated)
   */
  list: () =>
    client.get<{ count: number; results: SmartNudge[] }>('/ai-coach/nudges/'),
};
