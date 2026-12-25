import client from './client';
import type { PriceQuotes } from '@/lib/pricing';

export interface CourseCategory {
  id: number;
  name: string;
  slug: string;
  parent: number | null;
  description: string;
  icon: string;
  order: number;
  subcategories: CourseCategory[];
  course_count: number;
}

export interface CourseListItem {
  id: number;
  title: string;
  slug: string;
  subtitle: string;
  thumbnail: string | null;
  // WebP responsive image fields
  thumbnail_webp?: string | null;
  thumbnail_webp_retina?: string | null;
  thumbnail_small?: string | null;
  thumbnail_srcset?: {
    srcset: string | null;
    sizes: string;
  } | null;
  category: number;
  category_name: string;
  difficulty: string;
  pricing_type: string;
  /** EGP base price (decimal string from the API, always a whole number for paid courses). */
  price: string;
  /** Always the canonical base currency (EGP). */
  currency: string;
  is_free: boolean;
  /** Whole-number EGP price; null for free courses. */
  base_price_egp: number | null;
  /** Server-derived equivalents per display currency ({} for free courses). */
  price_quotes: PriceQuotes;
  duration_hours: number;
  total_cards: number;
  total_points: number;
  enrollment_count?: number;
  /** Decimal string; "0.00" or empty means no rating yet. */
  average_rating: string;
  is_featured: boolean;
  instructor_name: string;
  is_enrolled: boolean;
  user_progress: {
    progress_percentage: number;
    cards_revealed: number;
    points_earned: number;
    status: string;
  } | null;
  learning_outcomes: string[];
  /** 2 = the guided path (/learn/) can exist for this course. */
  structure_version?: number;
}

export interface CourseDetail extends Omit<CourseListItem, 'category'> {
  description: string;
  cover_image: string | null;
  age_group: string;
  language: string;
  prerequisites: string;
  instructor_bio: string;
  published_at: string;
  category: CourseCategory;
  card_breakdown: Record<string, number>;
  reviews_summary: {
    count: number;
    average: number;
    distribution: Record<string, number>;
  };
  preview_cards: CardType[];
}

export interface CardType {
  id: number;
  card_id: string;
  card_type: 'knowledge' | 'quiz' | 'action' | 'discussion' | 'power';
  title: string;
  content: string;
  details: Record<string, unknown>;
  points: number;
  order: number;
  is_preview: boolean;
  is_revealed?: boolean;
  is_completed?: boolean;
  user_answer?: unknown;
  is_correct?: boolean | null;
  lesson_id?: number | null;
  /** Guided mode (O19-3.2b): true while earlier cards are not completed. */
  locked?: boolean;
}

export interface CourseContent {
  id: number;
  title: string;
  slug: string;
  total_cards: number;
  total_points: number;
  cards: CardType[];
  enrollment: Enrollment | null;
  learning_mode?: 'browse' | 'guided';
  next_card_id?: number | null;
}

export interface Enrollment {
  id: number;
  course: number;
  course_title: string;
  course_slug: string;
  course_thumbnail: string | null;
  course_category: string;
  course_total_cards: number;
  course_total_points: number;
  course_structure_version?: number;
  status: string;
  progress_percentage: number;
  cards_revealed: number;
  points_earned: number;
  enrolled_at: string;
  last_accessed_at: string;
  completed_at: string | null;
}

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface Review {
  id: number;
  user: number;
  course: number;
  rating: number;
  review_text: string;
  is_approved: boolean;
  created_at: string;
  user_name: string;
}

export interface ProgressStats {
  progress_percentage: number;
  cards_revealed: number;
  points_earned: number;
  status: string;
}

export interface CardActionResponse {
  card_id: number;
  is_revealed?: boolean;
  is_completed?: boolean;
  is_correct?: boolean | null;
  feedback?: string;
  points_awarded?: number;
  progress: ProgressStats;
  course_completed?: boolean;
  assessment_required?: boolean;
  certificate?: {
    generated: boolean;
    certificate_id: string | null;
    download_url: string | null;
    // Set only when the plan does not include the certificate yet. It is issued later.
    pending_plan?: boolean;
    message_en?: string;
    message_ar?: string;
  } | null;
}

export interface DashboardStats {
  total_enrollments: number;
  active_courses: number;
  completed_courses: number;
  total_points_earned: number;
}

// --- API functions ---

/** Parameter type for course fetching */
type CourseFetchParams = Record<string, string | number | boolean | undefined>;

export const coursesApi = {
  fetchAll: (params?: CourseFetchParams) =>
    client.get<PaginatedResponse<CourseListItem>>('/courses/', { params }),

  fetchBySlug: (slug: string) =>
    client.get<CourseDetail>(`/courses/${slug}/`),

  fetchContent: (slug: string) =>
    client.get<CourseContent>(`/courses/${slug}/content/`),

  fetchPreview: (slug: string) =>
    client.get<CardType[]>(`/courses/${slug}/preview/`),

  enroll: (slug: string) =>
    client.post<Enrollment>(`/courses/${slug}/enroll/`),

  fetchReviews: (slug: string, params?: CourseFetchParams) =>
    client.get<PaginatedResponse<Review>>(`/courses/${slug}/reviews/`, { params }),
};

export const categoriesApi = {
  fetchAll: () => client.get<CourseCategory[]>('/categories/'),
};

export const cardsApi = {
  reveal: (cardId: number) =>
    client.post<CardActionResponse>(`/cards/${cardId}/reveal/`),

  complete: (cardId: number, userAnswer: unknown) =>
    client.post<CardActionResponse>(`/cards/${cardId}/complete/`, { user_answer: userAnswer }),
};

// Learning journey (P01). Every call returns 404 while JOURNEY_V2_ENABLED is off or the course is v1.
export interface JourneyCardRef {
  id: number;
  card_id: string;
  title: string;
  card_type: CardType['card_type'];
  phase: string | null;
  completed?: boolean;
}

export interface JourneyLesson {
  id: number;
  title: string;
  position: number;
  status: 'locked' | 'in_progress' | 'completed' | 'mastered' | string;
  mastery: number;
  locked_reason: string | null;
  /** P01-S2-T01: optional so older servers still type-check. */
  estimated_min?: number;
  summary?: string;
  summary_ar?: string;
  objectives?: { text: string; text_ar: string; bloom_level: string }[];
  cards: JourneyCardRef[];
}

export interface JourneyOutline {
  course: { id: number; slug: string; title: string };
  unlock_policy: string;
  mastery_threshold: number;
  /** P02: true when the server flag MASTERY_CHECK_ENABLED is on. Absent on older servers. */
  mastery_check_enabled?: boolean;
  next_card_id: number | null;
  /** P02 S2: true when the server flag LEARN_MASTERY_UX_ENABLED is on. Absent or false: the player stays as before. */
  mastery_ux?: boolean;
  /** P02 S2 T08: worked-example cards the learner already knows (optional for them). */
  optional_card_ids?: number[];
  modules: { id: number; title: string; position: number; status: string; mastery: number; lessons: JourneyLesson[] }[];
}

export interface MasteryCheckCardRef {
  id: number;
  title: string;
  title_ar: string;
  type: string;
}

export interface MasteryCheckRemediation {
  weakest: { type: 'concept' | 'lesson'; id: number };
  explanation: MasteryCheckCardRef | null;
  worked_example: MasteryCheckCardRef | null;
  variants: MasteryCheckCardRef[];
}

export interface MasteryCheckSummary {
  check_id: number;
  module_id: number;
  status: 'open' | 'passed' | 'failed';
  score: number | null;
  threshold: number;
  passed: boolean;
  remediation: MasteryCheckRemediation | null;
}

export interface MasteryCheckStart extends MasteryCheckSummary {
  attempt_no: number;
  items: (JourneyCardPublic & { is_scenario: boolean })[];
}

export interface MasteryCheckResult extends MasteryCheckSummary {
  items: { card_id: number; correct: boolean; score: number; explanation: string | null }[];
}

export interface MasteryCheckStatus {
  module_id: number;
  threshold: number;
  attempts: number;
  passed: boolean;
  open_check_id: number | null;
  last: MasteryCheckSummary | null;
}

export interface JourneyNextCard extends JourneyCardRef {
  lesson_id: number | null;
}

export interface JourneyAttemptResult {
  card_id: number;
  is_correct: boolean | null;
  score: number | null;
  feedback: string | null;
  attempts: number;
  lesson: { id: number; status: string; mastery: number } | null;
  next_card_id: number | null;
  /** Optional: text per option (same order as options), null where there is none. */
  per_option_feedback?: (string | null)[] | null;
  /** Optional: id of the card that taught this, shown as a review link after a wrong answer. */
  review_card_id?: number | null;
  /** Optional: why the answer is right, from the attempt response. */
  explanation?: string;
  per_option_feedback_ar?: (string | null)[] | null;
  explanation_ar?: string;
  /** P02 S2: what to do next. target_id is the teaching card to review after a wrong answer. */
  next_step?: { type: 'continue' | 'retry'; target_id: number | null; hint: string } | null;
  /** P02 S2: how this answer moved the learner's mastery of the card's concept. null when not graded or no concept. */
  mastery_delta?: {
    concept_id: number; p_before: number; p_after: number; delta: number;
    mastered: boolean; misconception: boolean; attempts: number;
  } | null;
}

/** Learner-safe card body from /journey/card/<id>/. Answer keys are removed by the server. */
export interface JourneyCardPublic {
  id: number;
  card_id: string;
  title: string;
  title_ar: string;
  type: CardType['card_type'];
  variant: string;
  phase: string | null;
  content: string;
  content_ar: string;
  details: Record<string, unknown>;
  details_ar: Record<string, unknown>;
  /** P17: a published beat scene. Present only when the server flag is on and the card has one. */
  experience?: { version: number; spec: { elements: unknown[]; beats: unknown[] } };
}

// P18 AI Control (staff only). The API never returns a secret: only a fingerprint.
export interface AICredential {
  id: number;
  provider: string;
  label: string;
  region: string;
  fingerprint: string;
  version: number;
  is_active: boolean;
  last_tested_at: string | null;
  last_test_ok: boolean | null;
}

export interface AIRouteSaved {
  id: number;
  task: string;
  provider: string;
  model_id: string;
  fallback: string[];
  enabled: boolean;
  warning: string | null;
}

export interface AIRouteRow {
  task: string;
  source: 'default' | 'override';
  provider: string;
  model_id: string;
  fallback: string[];
  enabled: boolean;
  default_chain: string[];
}

export interface AISwitches {
  enabled: boolean;
  disabled_tasks: string[];
  tasks: string[];
}

export interface AIBudgetRow {
  id: number;
  scope: string;
  period: 'daily' | 'monthly';
  max_calls: number | null;
  max_tokens: number | null;
  max_usd: string | null;
  alert_pct: number;
  enabled: boolean;
  used: { calls: number; tokens: number; usd: number };
  pct: { calls?: number; tokens?: number; usd?: number };
  state: 'ok' | 'alert' | 'breached' | 'off';
}

export interface AIBudgets {
  results: AIBudgetRow[];
  alerts: { scope: string; period: string; state: string }[];
  scopes: string[];
}

export interface AIBudgetInput {
  scope: string;
  period: 'daily' | 'monthly';
  max_calls: number | null;
  max_tokens: number | null;
  max_usd: string | null;
  alert_pct: number;
  enabled: boolean;
  reason: string;
}

export interface StaffMFAStatus {
  enrolled: boolean;
  verified_recently: boolean;
  window_minutes: number;
  recovery_codes_left: number;
  required: boolean;
}

export const staffMfaApi = {
  status: () => client.get<StaffMFAStatus>('/auth/staff-mfa/status/'),
  /** Needs the current password; also a device code when one is already set up. */
  enrol: (password: string, code?: string) =>
    client.post<{ otpauth_uri: string }>('/auth/staff-mfa/enrol/', { password, ...(code ? { code } : {}) }),
  confirm: (code: string) => client.post<{ recovery_codes: string[] }>('/auth/staff-mfa/confirm/', { code }),
  verify: (d: { code?: string; recovery_code?: string }) =>
    client.post<{ verified: boolean; low_recovery_codes?: boolean }>('/auth/staff-mfa/verify/', d),
};

/** P20-A2 admin mailboxes. Write-only secret: the API never returns it, only has_secret. */
export interface MailboxRow {
  id: number;
  name: string;
  email: string;
  provider: string;
  display_name: string;
  is_active: boolean;
  daily_send_limit: number;
  has_secret: boolean;
  uses_file_fallback: boolean;
  updated_at: string | null;
}

export const mailboxApi = {
  list: () => client.get<{ results: MailboxRow[]; max_mailboxes: number | null }>('/admin/mailboxes/'),
  setCredential: (id: number, d: { secret: string; reason: string }) =>
    client.post<MailboxRow>(`/admin/mailboxes/${id}/credential/`, d),
};

export const aiControlApi = {
  budgets: () => client.get<AIBudgets>('/admin/ai-control/budgets/'),
  saveBudget: (d: AIBudgetInput) => client.post<AIBudgetRow>('/admin/ai-control/budgets/', d),
  credentials: () => client.get<{ results: AICredential[] }>('/admin/ai-control/credentials/'),
  createCredential: (d: { provider: string; label: string; region?: string; secret: string; reason: string }) =>
    client.post<AICredential>('/admin/ai-control/credentials/', d),
  rotateCredential: (id: number, d: { secret: string; reason: string }) =>
    client.post<AICredential>(`/admin/ai-control/credentials/${id}/rotate/`, d),
  testCredential: (id: number, reason: string) =>
    client.post<{ validated: boolean; message: string; credential: AICredential }>(
      `/admin/ai-control/credentials/${id}/test/`,
      { reason },
    ),
  routes: () => client.get<{ results: AIRouteRow[] }>('/admin/ai-control/routes/'),
  resetRoute: (task: string, reason: string) =>
    client.post<{ task: string; reset: boolean }>('/admin/ai-control/routes/reset/', { task, reason }),
  switches: () => client.get<AISwitches>('/admin/ai-control/switches/'),
  setSwitch: (d: { scope: string; enabled: boolean; reason: string }) =>
    client.post<AISwitches>('/admin/ai-control/switches/', d),
  saveRoute: (d: { task: string; provider: string; model_id: string; fallback: string[]; enabled: boolean; reason: string }) =>
    client.post<AIRouteSaved>('/admin/ai-control/routes/', d),
};

// P08-S2 T11 + T13: read-only reports under AI control
export interface SearchQueryReport {
  enabled: boolean;
  days: number;
  results: { query: string; count: number }[];
}
export interface CourseHealthRow {
  course_id: number;
  title: string;
  title_ar: string;
  day: string;
  issues: ('stale' | 'weak_completion' | 'bad_questions')[];
  stale_days: number;
  enrolled: number;
  completed: number;
  bad_card_ids: number[];
  // P27-05: present on every row; doer_ratio is null when there is no learner activity.
  doer_ratio?: number | null;
  doer_low?: boolean;
  doer_self_reported_n?: number;
}
export const aiInsightsApi = {
  searchQueries: () => client.get<SearchQueryReport>('/admin/ai-control/search-queries/'),
  courseHealth: () => client.get<{ enabled: boolean; results: CourseHealthRow[] }>('/admin/ai-control/course-health/'),
};

export const journeyApi = {
  card: (slug: string, cardId: number) =>
    client.get<JourneyCardPublic>(`/courses/${slug}/journey/card/${cardId}/`),

  outline: (slug: string) =>
    client.get<JourneyOutline>(`/courses/${slug}/journey/outline/`),

  next: (slug: string) =>
    client.get<{ card: JourneyNextCard | null }>(`/courses/${slug}/journey/next/`),

  /** P17 T7: mark one beat of a scene card done. Safe to repeat. */
  completeBeat: (slug: string, cardId: number, beatIndex: number) =>
    client.post<{ completed_beats: number[]; total_beats: number; all_beats_done: boolean }>(
      `/courses/${slug}/journey/card/${cardId}/beats/${beatIndex}/complete/`, {},
    ),

  attempt: (slug: string, cardId: number, body: { answer: unknown; time_spent_sec?: number; hint_level_used?: number; confidence?: number }) =>
    client.post<JourneyAttemptResult>(`/courses/${slug}/journey/card/${cardId}/attempt/`, body),

  /** P02 Module Mastery Check. 404 while the server flag is off. */
  masteryStatus: (slug: string, moduleId: number) =>
    client.get<MasteryCheckStatus>(`/courses/${slug}/journey/modules/${moduleId}/mastery-check/`),

  masteryStart: (slug: string, moduleId: number) =>
    client.post<MasteryCheckStart>(`/courses/${slug}/journey/modules/${moduleId}/mastery-check/start/`, {}),

  masterySubmit: (slug: string, moduleId: number, checkId: number, answers: Record<string, unknown>) =>
    client.post<MasteryCheckResult>(
      `/courses/${slug}/journey/modules/${moduleId}/mastery-check/${checkId}/submit/`, { answers },
    ),
};

export const enrollmentsApi = {
  fetchMyCourses: (params?: { order?: 'recent' }) =>
    client.get<PaginatedResponse<Enrollment>>('/enrollments/my-courses/', { params }),

  fetchMyProgress: () =>
    client.get<DashboardStats>('/my-progress/'),
};

// Dashboard Stats types
export interface DashboardStatsData {
  enrollments: {
    total: number;
    active: number;
    completed: number;
  };
  certificates: {
    count: number;
    recent: Array<{
      id: number;
      certificate_id: string;
      course__title: string;
      course__title_ar: string;
      issued_at: string;
      pdf_file: string;
    }>;
  };
  badges: {
    count: number;
    recent: Array<{
      id: number;
      badge__title: string;
      badge__title_ar: string;
      badge__icon: string;
      badge__color_hex: string;
      badge__rarity: string;
      earned_at: string;
    }>;
  };
  streak: {
    current: number;
    longest: number;
    last_activity: string | null;
  };
  xp: {
    total: number;
    current_level: number;
    level_name: string;
  };
  profile: {
    learning_pace: string;
    skill_level: string;
    language: string;
  };
}

export const dashboardApi = {
  getStats: () =>
    client.get<DashboardStatsData>('/auth/users/me/dashboard-stats/'),
};

export interface ReviewQueueItem {
  id: number;
  source_type: string;
  source_id: number;
  title: string;
  course: string;
  due_at: string;
  state: number;
  reps: number;
}

export interface ReviewQueueResponse {
  items: ReviewQueueItem[];
  caps: { new: number; reviews: number };
  remaining: { new: number; reviews: number };
  total_due: number;
  new_due: number;
  review_due: number;
  backlog: number;
  next_available_at: string | null;
}

export const reviewQueueApi = {
  today: () => client.get<ReviewQueueResponse>('/learning/review/today/'),
  seed: () => client.post<{ seeded: number }>('/learning/review/seed/'),
  rate: (itemId: number, rating: 1 | 2 | 3 | 4) =>
    client.post<{ id: number; due_at: string; state: number; reps: number }>(
      `/learning/review/${itemId}/rate/`, { rating },
    ),
};

export const reviewsApi = {
  create: (data: { course: number; rating: number; review_text: string }) =>
    client.post<Review>('/reviews/', data),
};

export const authApi = {
  login: (email: string, password: string) =>
    client.post('/auth/login/', { email, password }),

  register: (data: { email: string; password1: string; password2: string; first_name: string; last_name: string; age_confirmed: boolean }) =>
    client.post('/auth/register/', data),

  logout: () => client.post('/auth/logout/'),

  /** EDU-SEC-10: end every session of this account (all devices). */
  revokeAllSessions: () => client.post<{ detail: string; revoked: number }>('/auth/sessions/revoke/'),

  getUser: () => client.get('/auth/user/'),

  /** P03 T18: hide (true) or show (false) the signed-in learner on every leaderboard. */
  setLeaderboardOptOut: (optOut: boolean) =>
    client.patch('/auth/user/', { profile: { leaderboard_opt_out: optOut } }),

  refreshToken: () => client.post('/auth/token/refresh/'),

  forgotPassword: (email: string) =>
    client.post('/auth/user/reset-password/', { email }),

  resetPassword: (uid: string, token: string, new_password1: string, new_password2: string) =>
    client.post('/auth/user/reset-password/confirm/', { uid, token, new_password1, new_password2 }),

  // Social login
  // age_confirmed: only a NEW social account needs it (18+ only); the server ignores it for existing users.
  googleLogin: (credential: string, ageConfirmed = false) =>
    client.post('/auth/social/google/', { credential, age_confirmed: ageConfirmed }),

  githubLogin: (code: string, ageConfirmed = false) =>
    client.post('/auth/social/github/', { code, age_confirmed: ageConfirmed }),

  // Cognito (available when configured)
  // ageConfirmed: send true only after the user ticked the 18+ box (a new account needs it).
  cognitoLogin: (email: string, password: string, ageConfirmed = false) =>
    client.post('/auth/cognito/login/', { email, password, age_confirmed: ageConfirmed }),

  cognitoRegister: (data: { email: string; password: string; first_name: string; last_name: string; age_confirmed: boolean }) =>
    client.post('/auth/cognito/register/', data),

  verifyEmail: (email: string, code: string) =>
    client.post('/auth/cognito/verify-email/', { email, code }),

  resendCode: (email: string) =>
    client.post('/auth/cognito/resend-code/', { email }),

  verifyMFA: (data: { session: string; code: string; email: string; challenge_name: string; age_confirmed?: boolean }) =>
    client.post('/auth/cognito/mfa/verify/', data),
};

// Career Goal types
export interface CareerGoal {
  id: number;
  title: string;
  title_ar: string;
  slug: string;
  icon: string;
  color_hex: string;
  description: string;
  description_ar: string;
  difficulty_level: 'beginner' | 'intermediate' | 'advanced';
  avg_timeline_months: number;
  skills_required: string[];
  career_paths: string[];
  salary_range: string;
  demand_level: 'low' | 'medium' | 'high';
  active: boolean;
}

// Roadmap types
export interface Milestone {
  id: number;
  position: number;
  title: string;
  description?: string;
  course?: {
    id: number;
    title: string;
    slug: string;
    thumbnail?: string;
  };
  xp_reward: number;
  is_completed?: boolean;
}

export interface Stage {
  id: number;
  position: number;
  title: string;
  description: string;
  estimated_weeks: number;
  milestones: Milestone[];
}

export interface Roadmap {
  id: number;
  title: string;
  slug: string;
  description: string;
  icon: string;
  color_hex: string;
  difficulty_level: 'beginner' | 'intermediate' | 'advanced';
  total_estimated_hours: number;
  total_stages: number;
  total_milestones: number;
  total_xp: number;
  stages: Stage[];
}

export const careersApi = {
  fetchGoals: () =>
    client.get<CareerGoal[]>('/careers/goals/'),

  fetchGoalBySlug: (slug: string) =>
    client.get<CareerGoal>(`/careers/goals/${slug}/`),

  fetchRoadmap: (slug: string) =>
    client.get<Roadmap>(`/careers/goals/${slug}/roadmap/`),

  selectPath: (slug: string) =>
    client.post(`/careers/goals/${slug}/select/`),

  fetchMyPath: () =>
    client.get<UserCareerGoal>('/careers/my-goals/active/'),
};

// User Career Goal types
export interface UserCareerGoal {
  id: number;
  career_goal: {
    id: number;
    title: string;
    slug: string;
    icon: string;
    color_hex: string;
    description: string;
  };
  progress_percentage: number;
  started_at: string;
  completed_milestones: number[];
  current_stage: {
    id: number;
    title: string;
    position: number;
  } | null;
  next_milestone: {
    id: number;
    title: string;
    course?: {
      id: number;
      title: string;
      slug: string;
    };
  } | null;
  xp_earned: number;
  estimated_days_remaining: number;
  roadmap: Roadmap;
}

// Leaderboard types
export interface LeaderboardEntry {
  rank: number;
  user: {
    /** Staff views only. Learners never receive other users' ids. */
    id?: number;
    display_name?: string;
    username?: string;
    avatar?: string;
  };
  /** True on the signed-in learner's own row. */
  is_self?: boolean;
  total_xp: number;
  current_level: number;
  level_title: string;
  badges_count: number;
  courses_completed: number;
}

export interface LeaderboardResponse {
  leaderboard: LeaderboardEntry[];
  user_rank?: {
    rank: number;
    total_xp: number;
    current_level: number;
    level_title?: string;
  };
}

export interface Domain {
  id: number;
  name: string;
  slug: string;
  icon?: string;
}

export interface DailyStreak {
  current_streak: number;
  longest_streak: number;
  last_activity_date: string | null;
}

export interface WeeklyGoal {
  id: number;
  week_start: string;
  goal_cards: number;
  completed_cards: number;
  progress_percentage: number;
  is_completed: boolean;
  days_remaining: number;
  weekly_xp?: number;
  created_at: string;
  updated_at: string;
}

/** One row of GET /gamification/leaderboard/nearby/. Display name only, no ids. */
export interface NearbyLeaderboardEntry {
  rank: number;
  user: { display_name?: string; username?: string };
  total_xp: number;
  current_level: number;
  level_title: string;
  is_self?: boolean;
}

export interface NearbyLeaderboardResponse {
  leaderboard: NearbyLeaderboardEntry[];
  user_rank?: { rank: number; total_xp: number; current_level: number; level_title?: string };
  period: string;
  /** True when the caller opted out: the window is empty. */
  hidden?: boolean;
}

/** GET /gamification/leagues/me/ . Names only, no ids. 404 while LEAGUES_ENABLED is off. */
export interface MyLeagueResponse {
  week_start: string;
  week_end: string;
  tier: number;
  tier_name: string;
  max_tier: number;
  hidden: boolean;
  standings: { rank: number; display_name: string; xp: number; is_self: boolean }[];
  last_result: { week_start: string; rank: number; outcome: 'promoted' | 'stayed' | 'demoted' } | null;
}

export const gamificationApi = {
  fetchMyLeague: () => client.get<MyLeagueResponse>('/gamification/leagues/me/'),

  /** 404 while LEADERBOARD_NEARBY_ENABLED is off. */
  fetchLeaderboardNearby: (period: 'all_time' | 'daily' | 'weekly' | 'monthly' = 'all_time') =>
    client.get<NearbyLeaderboardResponse>('/gamification/leaderboard/nearby/', { params: { period } }),

  fetchLeaderboard: (domainId?: number, limit = 100, period: 'all_time' | 'daily' | 'weekly' | 'monthly' = 'all_time') => {
    const params: Record<string, string> = { limit: limit.toString(), period };
    if (domainId) params.domain = domainId.toString();
    return client.get<LeaderboardResponse>('/gamification/leaderboard/', { params });
  },

  fetchStreak: () =>
    client.get<DailyStreak>('/gamification/streak/'),

  fetchWeeklyGoal: () =>
    client.get<WeeklyGoal>('/gamification/weekly-goal/'),

  setWeeklyGoal: (goalCards: number) =>
    client.post<WeeklyGoal>('/gamification/weekly-goal/set/', { goal_cards: goalCards }),

  fetchGlobalChallenges: (status?: string) => {
    const params: Record<string, string> = {};
    if (status) params.status = status;
    return client.get('/gamification/global-challenges/', { params });
  },

  joinChallenge: (id: number) =>
    client.post(`/gamification/global-challenges/${id}/join/`),

  fetchChallengeLeaderboard: (id: number) =>
    client.get(`/gamification/global-challenges/${id}/leaderboard/`),

  fetchMyChallenges: () =>
    client.get('/gamification/global-challenges/my_challenges/'),
};

export const domainsApi = {
  fetchAll: () => client.get<Domain[]>('/domains/'),
};

// Badge types
export interface Badge {
  id: number;
  title: string;
  title_ar: string;
  description: string;
  description_ar: string;
  icon: string;
  color_hex?: string;
  badge_type: 'achievement' | 'streak' | 'milestone' | 'special';
  criteria_type: string;
  criteria_value: number;
  xp_reward: number;
  rarity?: 'common' | 'uncommon' | 'rare' | 'epic' | 'legendary';
  active: boolean;
}

export interface UserBadge {
  id: number;
  badge: {
    id: number;
    title: string;
    title_ar: string;
    icon: string;
    color_hex?: string;
    badge_type: string;
    xp_reward: number;
  };
  earned_at: string;
}

export interface BadgeWithStatus extends Badge {
  earned: boolean;
  earned_at?: string;
  progress?: number;
}

export const badgesApi = {
  fetchAll: (badgeType?: string) => {
    const params = badgeType ? { badge_type: badgeType } : undefined;
    return client.get<Badge[]>('/gamification/badges/', { params });
  },

  fetchMyBadges: () =>
    client.get<UserBadge[]>('/gamification/my-badges/'),

  fetchRecentBadges: () =>
    client.get<UserBadge[]>('/gamification/my-badges/recent/'),
};

// Notification types
export interface Notification {
  id: number;
  notif_type: 'achievement' | 'course' | 'streak' | 'reminder' | 'system' | 'social';
  title: string;
  body: string;
  action_url?: string;
  action_text?: string;
  related_type?: string;
  related_id?: number;
  is_read: boolean;
  read_at?: string;
  created_at: string;
}

export interface NotificationsResponse {
  count: number;
  next: string | null;
  previous: string | null;
  results: Notification[];
}

export const notificationsApi = {
  fetchAll: (params?: { notif_type?: string; is_read?: boolean }) =>
    client.get<NotificationsResponse>('/notifications/', { params }),

  fetchRecent: () =>
    client.get<Notification[]>('/notifications/recent/'),

  fetchUnreadCount: () =>
    client.get<{ unread_count: number }>('/notifications/unread-count/'),

  markAsRead: (id: number) =>
    client.post(`/notifications/${id}/read/`),

  markAsUnread: (id: number) =>
    client.post(`/notifications/${id}/unread/`),

  markAllAsRead: () =>
    client.post('/notifications/mark-all-read/'),

  delete: (id: number) =>
    client.delete(`/notifications/${id}/`),
};

// AI Coach types
export interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
  suggested_courses?: Array<{ title?: string; slug: string; reason?: string }>;
}

export interface ChatRequest {
  message: string;
  history?: ChatMessage[]; // ignored by the server since T-05d
  context?: {
    course_id?: number;
    card_id?: number;
    career_goal_id?: number;
  };
}

export interface ChatResponse {
  response: string;
  /** Courses Masar mentions; shown as links. The learner enrols explicitly. */
  suggested_courses?: Array<{ title: string; slug: string; reason: string }>;
  /** Deprecated: always empty since Masar no longer auto-enrols (EDU-002). */
  auto_enrolled?: Array<{ title: string; slug: string }>;
  bundle_created?: boolean;
  bundle_id?: number;
  course_request_created?: boolean;
  course_request_message?: string;
  course_request_message_ar?: string;
  closest_matches?: Array<{ title: string; slug: string }>;
}

export const aiCoachApi = {
  sendMessage: (request: ChatRequest) =>
    client.post<ChatResponse>('/ai-coach/chat/', request),

  // T-05d: the stored Masar chat of the current user.
  getHistory: () => client.get<{ messages: ChatMessage[] }>('/ai-coach/chat/'),
  clearHistory: () => client.delete('/ai-coach/chat/'),

  suggestionClick: (slug: string) =>
    client.post('/ai-coach/suggestion-click/', { slug }),

  analyzeAssessment: (answers: Array<{ question_id: number; answer: string; correct: boolean; difficulty: string }>) =>
    client.post<AssessmentAnalysisResponse>('/ai-coach/analyze/', { answers }),

  getPathRecommendation: (data: PathRecommendationRequest) =>
    client.post<PathRecommendationResponse>('/ai-coach/recommend/', data),

  getTutorHelp: (data: TutorHelpRequest) =>
    client.post<TutorHelpResponse>('/ai-coach/help/', data),

  evaluateSubmission: (data: SubmissionEvaluationRequest) =>
    client.post<SubmissionEvaluationResponse>('/ai-coach/evaluate/', data),

  getSuggestions: () =>
    client.get<CourseSuggestion[]>('/ai-coach/suggestions/'),
};

export interface SimulationInBundle {
  id: number;
  slug: string;
  title: string;
  title_ar: string;
  thumbnail: string | null;
  difficulty: string;
  experience_type: string;
  estimated_minutes: number;
  xp_reward: number;
  is_completed?: boolean;
  score?: number;
}

export interface CourseBundle {
  id: number;
  title: string;
  title_ar: string;
  description: string;
  description_ar: string;
  domain?: string;
  domain_ar?: string;
  courses: Array<{
    id: number;
    title: string;
    slug: string;
    thumbnail: string | null;
    difficulty: string;
    duration_hours: number;
    total_cards: number;
    is_enrolled?: boolean;
    user_progress?: number;
    is_paid?: boolean;
  }>;
  simulations?: SimulationInBundle[];
  course_count: number;
  simulation_count?: number;
  enrolled_count: number;
  skill_level: string;
  learning_goal: string;
  learning_outcomes?: string[];
  learning_outcomes_ar?: string[];
  estimated_hours?: number;
  is_active: boolean;
  is_featured?: boolean;
  is_paid?: boolean;
  is_enrolled?: boolean;
  user_progress?: number;
  created_at: string;
}

export interface CourseRequest {
  id: number;
  topic: string;
  description: string;
  status: 'pending' | 'approved' | 'rejected';
  created_at: string;
  admin_response?: string;
}

export const bundlesApi = {
  fetchAll: (params?: { domain?: string; search?: string }) =>
    client.get<PaginatedResponse<CourseBundle>>('/bundles/', { params }),

  fetchById: (id: number | string) =>
    client.get<CourseBundle>(`/bundles/${id}/`),

  fetchMyBundles: () =>
    client.get<{ results?: CourseBundle[]; data?: CourseBundle[] }>('/bundles/my-bundles/'),

  enroll: (id: number | string) =>
    client.post(`/bundles/${id}/enroll/`),
};

export type ProgramItemState = 'not_started' | 'in_progress' | 'completed' | string;

export interface ProgramSummary {
  slug: string;
  kind: 'diploma' | 'training' | string;
  title: string;
  title_en: string;
  title_ar: string;
  description: string;
  outcomes: string[];
  level: string;
  duration_hours: number | null;
  access_mode: 'free' | 'paid' | string;
  item_count: number;
}

export interface ProgramItemRow {
  order: number;
  required: boolean;
  capstone?: boolean;
  status: ProgramItemState;
  locked: boolean;
  type: 'course' | 'simulation';
  slug: string;
  title: string;
}

export interface ProgramCertificateRef {
  verification_code: string;
  issued_at: string;
  verify_path: string;
}

export interface ProgramCertificateRow extends ProgramCertificateRef {
  kind?: 'program' | 'simulation';
  program_slug: string | null;
  program_title: string;
}

export interface ProgramCertificateVerification {
  valid: boolean;
  status?: 'valid' | 'revoked' | 'unknown';
  message?: string;
  message_en?: string;
  message_ar?: string;
  certificate?: {
    kind: 'program' | 'simulation';
    program_title: string;
    program_kind: string;
    recipient_name: string;
    issued_at: string;
    verification_code: string;
    accent_color?: string | null;
  };
}

export interface ProgramEnrollmentState {
  status: string;
  progress_percentage: number | string;
  enrolled_at: string;
  completed_at: string | null;
  certificate?: ProgramCertificateRef | null;
  /** Present only while a cohort rule holds the certificate back (PROGRAMS_CERT_RULES_ENABLED). */
  certificate_hold?: { reasons: { code: string; en: string; ar: string }[] };
}

export interface ProgramDetail extends ProgramSummary {
  items: ProgramItemRow[];
  enrollment: ProgramEnrollmentState | null;
}

export interface ProgramLink {
  title: string;
  url: string;
}

export interface ProgramSessionRow {
  order: number;
  title: string;
  description: string;
  starts_at: string | null;
  duration_minutes: number;
  links_visible: boolean;
  join_url?: string;
  prework?: ProgramLink[];
  materials?: ProgramLink[];
}

// Every call answers 404 while the programs flag is off.
export const programsApi = {
  sessions: (slug: string) => client.get<{ results: ProgramSessionRow[] }>(`/programs/${slug}/sessions/`),
  list: () => client.get<{ results: ProgramSummary[] }>('/programs/'),
  detail: (slug: string) => client.get<ProgramDetail>(`/programs/${slug}/`),
  enroll: (slug: string, body?: { confirm_18?: boolean }) =>
    client.post<ProgramEnrollmentState>(`/programs/${slug}/enroll/`, body),
  mine: () => client.get<{ results: { program: ProgramSummary }[] }>('/programs/me/'),
  myCertificates: () => client.get<{ results: ProgramCertificateRow[] }>('/programs/me/certificates/'),
  verifyCertificate: (code: string) =>
    client.get<ProgramCertificateVerification>(`/programs/certificates/verify/${encodeURIComponent(code)}/`),
};

export interface SkillTreeNode {
  id: number;
  name_en: string;
  name_ar: string;
  domain: string | null;
  level: number;
}
export interface SkillTreeData {
  max_level: number;
  nodes: SkillTreeNode[];
  edges: { source: number; target: number; type: string }[];
}

// Answers 404 while the skill tree flag is off.
export const skillTreeApi = {
  get: (domain?: string) =>
    client.get<SkillTreeData>('/knowledge/skill-tree/', { params: domain ? { domain } : undefined }),
};

export const courseRequestsApi = {
  create: (data: { topic: string; description: string }) =>
    client.post<CourseRequest>('/courses/requests/', data),

  fetchMine: () =>
    client.get<CourseRequest[]>('/courses/requests/mine/'),
};

export interface CourseSuggestion {
  id: number;
  title: string;
  title_ar: string;
  slug: string;
  category: string;
  thumbnail: string | null;
  reason: string;
  reason_ar: string;
}

// Assessment Analysis types
export interface AssessmentAnalysisResponse {
  overall_level: 'beginner' | 'intermediate' | 'advanced';
  score: number;
  strengths: string[];
  weaknesses: string[];
  recommendations: string[];
}

// Path Recommendation types
export interface PathRecommendationRequest {
  user_profile: {
    time_commitment?: number;
    current_skills?: string[];
    preferred_learning_style?: string;
  };
  career_goal: string;
  skill_level: 'beginner' | 'intermediate' | 'advanced';
}

export interface PathRecommendationResponse {
  courses: Array<{
    id: number;
    title: string;
    slug: string;
  }>;
  timeline_weeks: number;
  sequence: string[];
  milestones: string[];
}

// Tutor Help types
export interface TutorHelpRequest {
  question: string;
  card_content: string;
  context?: {
    course_id?: number;
    card_id?: number;
  };
}

export interface TutorHelpResponse {
  response: string;
  related_concepts?: string[];
}

// Submission Evaluation types
export interface SubmissionEvaluationRequest {
  assignment_instructions: string;
  submission_text: string;
  rubric: {
    criteria: string;
    max_points: number;
  }[];
}

export interface SubmissionEvaluationResponse {
  score: number;
  strengths: string[];
  improvements: string[];
  feedback: string;
  criteria_scores?: Array<{
    criteria: string;
    score: number;
    max_points: number;
  }>;
}

// Analytics types
export interface UserActivity {
  id: number;
  activity_type: string;
  course?: {
    id: number;
    title: string;
  };
  card?: {
    id: number;
    title: string;
  };
  xp_earned: number;
  created_at: string;
  metadata?: Record<string, unknown>;
}

export interface UserLearningStats {
  total_xp: number;
  current_level: number;
  level_name: string;
  courses_completed: number;
  cards_completed: number;
  current_streak: number;
  longest_streak: number;
  total_learning_minutes: number;
  badges_earned: number;
}

export const analyticsApi = {
  getMyActivity: (params?: { activity_type?: string; limit?: number }) =>
    client.get<PaginatedResponse<UserActivity>>('/analytics/activity/', { params }),

  getMyStats: () =>
    client.get<UserLearningStats>('/analytics/my-stats/'),

  getMyInsights: () =>
    client.get<LearnerInsights>('/analytics/my-insights/'),
};

export type LearnerInsights =
  | { enabled: false }
  | {
      enabled: true;
      mastery: {
        concepts_tracked: number;
        concepts_mastered: number;
        average_mastery: number;
        misconceptions: number;
        weakest: { name_en: string; name_ar: string; p_mastery: number }[];
      };
      time: { days: number; minutes: number };
      review: { window_days: number; days_reviewed: number };
    };

// Certificate types
export interface Certificate {
  id: number;
  certificate_id: string;
  user: {
    id: number;
    first_name: string;
    last_name: string;
    email: string;
  };
  course: {
    id: number;
    title: string;
    slug: string;
  };
  completion_date: string;
  final_score: number | null;
  total_xp_earned: number;
  time_spent_minutes: number;
  pdf_file: string | null;
  share_url: string;
  verification_code: string;
  created_at: string;
}

/** What CertificateVerificationSerializer sends (flat). The page also accepts the old nested shape. */
export interface CertificateVerifyPayload {
  certificate_id?: string;
  user_name?: string;
  course_title?: string;
  issued_date?: string;
  completion_date: string;
  final_score?: number | null;
  is_valid?: boolean;
  is_revoked?: boolean;
  // Old nested shape, kept so an older response still renders.
  user?: { first_name: string; last_name: string; email: string };
  course?: { title: string; slug: string };
  time_spent_minutes?: number;
  total_xp_earned?: number;
  verification_code?: string;
}

export interface CertificateVerification {
  /** The API sends `verified`. `valid` is the old name. */
  verified?: boolean;
  valid?: boolean;
  certificate?: CertificateVerifyPayload;
  message?: string;
}

export const certificatesApi = {
  fetchAll: () =>
    client.get<Certificate[]>('/certificates/'),

  fetchById: (id: number) =>
    client.get<Certificate>(`/certificates/${id}/`),

  download: (id: number) =>
    client.get<Blob>(`/certificates/${id}/download/`, { responseType: 'blob' }),

  verify: (verificationCode: string) =>
    client.get<CertificateVerification>(`/certificates/verify/${verificationCode}/`),
};

// Marketing types
export interface BrandAsset {
  id: number;
  name: string;
  asset_type: 'logo' | 'favicon' | 'og_image' | 'apple_touch_icon';
  file_url: string;
  is_active: boolean;
}

export interface LandingContent {
  id: number;
  section: string;
  content_en: string;
  content_ar: string;
  is_active: boolean;
}

export interface Testimonial {
  id: number;
  name: string;
  name_ar: string;
  role: string;
  role_ar: string;
  quote: string;
  quote_ar: string;
  avatar_url: string;
  is_featured: boolean;
  order: number;
}

export interface WelcomeMessage {
  message: string;
  message_ar: string;
  category: string;
  display_frequency: number;
}

export interface LandingSectionRow {
  key: string;
  position: number;
  visible: boolean;
  title_en: string;
  title_ar: string;
  cta_url: string;
}

export const landingSectionsApi = {
  fetch: () => client.get<{ sections: LandingSectionRow[] }>('/ops/landing-sections/'),
};

export const marketingApi = {
  fetchBrandAssets: () =>
    client.get<Record<string, BrandAsset>>('/marketing/brand-assets/'),

  fetchLandingContent: () =>
    client.get<Record<string, LandingContent>>('/marketing/landing-content/'),

  fetchTestimonials: () =>
    client.get<Testimonial[]>('/marketing/testimonials/'),

  fetchFeaturedTestimonials: () =>
    client.get<Testimonial[]>('/marketing/testimonials/featured/'),

  fetchWelcomeMessage: () =>
    client.get<WelcomeMessage>('/marketing/welcome-message/'),
};


// ─── Payments ────────────────────────────────────────────────────────────────

export interface PaymentOrder {
  id: number;
  item_type: 'course' | 'bundle';
  course: number | null;
  bundle: number | null;
  item_label: string;
  amount: string;
  currency: string;
  provider: string;
  status:
    | 'created' | 'pending' | 'authorized' | 'requires_action' | 'processing' | 'paid'
    | 'failed' | 'cancelled' | 'expired' | 'partially_refunded' | 'refunded' | 'disputed';
  reference?: string;
  provider_reference: string;
  paid_at: string | null;
  entitlement_granted: boolean;
  created_at: string;
}

export interface CheckoutResponse {
  order: PaymentOrder;
  checkout: {
    free?: boolean;
    provider?: string;
    redirect_url?: string | null;
    client_secret?: string | null;
    provider_reference?: string;
    extra?: Record<string, unknown>;
  };
  detail?: string;
  available_providers?: string[];
}

export const paymentsApi = {
  /** List payment providers usable right now (manual + any configured). */
  getProviders: (params?: { item_type: string; item_id: number }) =>
    client.get<{ providers: string[]; promo_enabled?: boolean; promo_field_visible?: boolean }>('/payments/providers/', { params }),

  /** Price a promo code (display only; the server re-checks it on checkout). 404 while the promo engine is off. */
  previewPromo: (params: { item_type: 'course' | 'bundle'; item_id: number; promo_code: string }) =>
    client.post<{ currency: string; original: string; discount: string; final: string }>(
      '/payments/promo/preview/', params),

  /** Create an order + start checkout for a course or bundle. */
  checkout: (params: { item_type: 'course' | 'bundle'; item_id: number; provider?: string; promo_code?: string }) =>
    client.post<CheckoutResponse>('/payments/checkout/', params),

  /** Funnel step "price shown" (P07-S2-T14). 404 while the server flag is off; callers ignore errors. */
  reportPricingViewed: (item_type: 'course' | 'bundle' | 'bundle_v2', item_id: number) =>
    client.post('/payments/funnel/', { stage: 'pricing_viewed', item_type, item_id }),

  /** The current user's order history. */
  getOrders: () => client.get<PaginatedResponse<PaymentOrder>>('/payments/orders/'),

  /** A single order (for polling status after redirect). */
  getOrder: (id: number) => client.get<PaymentOrder>(`/payments/orders/${id}/`),
};

// ─── FX / display currency (display-only; EGP always settles) ─────────────────

export interface FxRate {
  currency: string;
  rate: string | null;      // "1 base = rate * currency"; null when unavailable
  source: string;           // 'base' | 'manual' | 'external' | 'fallback'
  timestamp: string | null;
  available: boolean;
}

export interface FxRatesResponse {
  base_currency: string;
  rates: FxRate[];
}

export interface FxCurrenciesResponse {
  base_currency: string;
  display_currencies: string[];
  note: string;
}

export interface FxConversion {
  base_amount_minor: number;
  base_currency: string;
  display_amount_minor: number;
  display_currency: string;
  exchange_rate: string | null;
  exchange_rate_source: string;
  exchange_rate_timestamp: string | null;
  converted: boolean;        // false => fell back to base (display == base)
  is_display_only: boolean;  // never the settlement amount
}

export const fxApi = {
  /** Supported display currencies (base first); base is the only settlement currency. */
  getCurrencies: () => client.get<FxCurrenciesResponse>('/payments/fx/currencies/'),
  /** Current display rates (1 base = rate * currency), or unavailable. */
  getRates: () => client.get<FxRatesResponse>('/payments/fx/rates/'),
  /** Display-only convert a base (EGP) minor amount into a display currency. */
  convert: (baseAmountMinor: number, displayCurrency: string) =>
    client.get<FxConversion>('/payments/fx/convert/', {
      params: { base_amount_minor: baseAmountMinor, display_currency: displayCurrency },
    }),
};

// ── Practice ────────────────────────────────────────────────────────────

export type PracticeDifficulty = 'beginner' | 'intermediate' | 'advanced';
export type PracticeProblemType = 'coding' | 'written' | 'conceptual';

export interface PracticeProblemListItem {
  id: number;
  title: string;
  problem_type: PracticeProblemType;
  problem_type_display: string;
  difficulty: PracticeDifficulty;
  difficulty_display: string;
  language: string;
  tags: string[];
  domain: number | null;
  course: number | null;
  xp_reward: number;
}

export interface PracticeProblemDetail extends PracticeProblemListItem {
  prompt: string;
  starter_code: string;
  // EDU-O19-PRACTICE-STD (#73): the practice standard. Older servers omit these.
  objective?: string;
  skill?: string;
  completion_criteria?: string;
  pass_score?: number;
  prerequisites?: { id: number; title: string; passed: boolean }[];
}

export interface PracticeEvaluation {
  score: number;
  passed: boolean;
  strengths: string[];
  improvements: string[];
  feedback: string;
  next_steps: string[];
  /** Coding practice is not graded on the server yet. */
  ungraded?: boolean;
}

export interface PracticeAttempt {
  id: number;
  problem: number;
  submission: string;
  output: string;
  score: number;
  passed: boolean;
  feedback: string;
  evaluation: PracticeEvaluation;
  xp_awarded: number;
  created_at: string;
  graded_by?: 'server';
}

export interface PracticeListParams {
  difficulty?: PracticeDifficulty;
  problem_type?: PracticeProblemType;
  domain?: number;
  language?: string;
  search?: string;
}

export const practiceApi = {
  /** Browse the active practice problem bank. */
  fetchProblems: (params?: PracticeListParams) =>
    client.get<PaginatedResponse<PracticeProblemListItem> | PracticeProblemListItem[]>(
      '/practice/problems/',
      { params },
    ),

  /** Fetch a single problem to solve. */
  fetchProblem: (id: number) =>
    client.get<PracticeProblemDetail>(`/practice/problems/${id}/`),

  /** Submit an attempt for AI evaluation + XP. */
  submit: (id: number, data: { submission: string }) =>
    client.post<PracticeAttempt>(`/practice/problems/${id}/submit/`, data),

  /** The current user's recent attempts. */
  history: () =>
    client.get<PaginatedResponse<PracticeAttempt> | PracticeAttempt[]>('/practice/history/'),
};

// ── Practice v2 (drill) ───────────────────────────────────────────────────
// Every route answers 404 while PRACTICE_V2_ENABLED is off. The server never
// sends an answer key; these types carry none.

export type DrillFamily =
  | 'mcq_param'
  | 'multi_select'
  | 'numeric_calc'
  | 'code_trace'
  | 'chart_read'
  | 'diagnosis_logs'
  | 'design_critique'
  | 'sql_query'
  | 'expression';

export interface DrillChart {
  kind: 'bar' | 'line';
  labels: string[];
  series: { name: string; values: number[] }[];
}

export interface DrillRegion {
  id: string;
  label: string;
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface DrillTemplate {
  code: string;
  family: DrillFamily;
  title: string;
  bloom?: string;
  estimated_seconds?: number;
}

export type DrillInputs =
  | { type: 'single_choice'; options: { id: string; text: string }[]; log?: string }
  | { type: 'multi_choice'; options: { id: string; text: string }[] }
  | { type: 'hotspots'; regions: DrillRegion[] }
  | { type: 'number'; has_unit: boolean; chart?: DrillChart }
  | { type: 'text_output' }
  | { type: 'sql_query'; schema: string }
  | { type: 'expression'; variables: string[] }
  | { type: 'unsupported' };

export interface DrillInstance {
  id: number;
  template: string;
  family: DrillFamily;
  title: string;
  stem: string;
  inputs: DrillInputs;
  attempt_no: number;
  hints_total: number;
}

export type DrillSubmission =
  | { choice: string }
  | { selected: string[] }
  | { value: string; unit?: string }
  | { output: string }
  | { sql: string }
  | { expression: string };

export type DailyReason = 'new' | 'in_band' | 'needs_practice' | 'stretch';

export interface DailyDrillItem {
  code: string;
  family: DrillFamily;
  title: string;
  estimated_seconds?: number;
  reason: DailyReason;
  done: boolean;
}

export interface DailyDrill {
  date: string;
  size: number;
  completed: number;
  items: DailyDrillItem[];
}

export interface DrillResult {
  correct: boolean;
  score: number;
  per_part?: Record<string, unknown>;
  feedback_key: string;
  message: string;
  hints_used: number;
  revealed: boolean;
  xp_awarded: number;
  worked_solution?: string;
  attempt_id?: number;
}

export const drillApi = {
  templates: () => client.get<DrillTemplate[]>('/practice/v2/templates/'),

  daily: () => client.get<DailyDrill>('/practice/v2/daily/'),

  next: (template: string) => client.post<DrillInstance>('/practice/v2/next/', { template }),

  /** The Idempotency-Key makes a retry return the stored result and pay no second XP. */
  attempt: (
    id: number,
    body: { submission: DrillSubmission; time_spent_ms?: number },
    idempotencyKey: string,
  ) =>
    client.post<DrillResult>(`/practice/v2/instances/${id}/attempt/`, body, {
      headers: { 'Idempotency-Key': idempotencyKey },
    }),

  hint: (id: number) =>
    client.post<{ hint: string; hint_no: number; hints_left: number }>(`/practice/v2/instances/${id}/hint/`),

  reveal: (id: number) =>
    client.post<{ revealed: boolean; worked_solution: string }>(`/practice/v2/instances/${id}/reveal/`),
};

// ── Legal / Privacy / Consent ─────────────────────────────────────────────

export interface PolicyVersionDTO {
  id: number;
  policy_type: string;
  requires_acceptance: boolean;
  language: string;
  jurisdiction: string;
  audience: string;
  version: string;
  title: string;
  body: string;
  summary: string;
  status: string;
  effective_date: string | null;
  material_change: boolean;
  requires_reacceptance: boolean;
  requires_legal_review: boolean;
}

export interface ConsentState {
  code: string;
  name: string;
  name_ar: string;
  optional: boolean;
  granted: boolean;
}

export interface CookieCategoryDTO {
  code: 'necessary' | 'preferences' | 'analytics' | 'marketing';
  name: string;
  name_ar: string;
  description: string;
  description_ar: string;
  always_on: boolean;
  cookies: { name: string; provider: string; purpose: string; first_party: boolean; duration: string }[];
}

export interface CookiePrefsDTO {
  consent_id?: string;
  preferences: boolean;
  analytics: boolean;
  marketing: boolean;
  policy_version?: string;
  set?: boolean;
}

export interface PrivacyRequestDTO {
  id: number;
  request_type: 'access' | 'correction' | 'deletion' | 'export' | 'withdrawal' | 'complaint';
  status: string;
  details: string;
  jurisdiction: string;
  due_date: string | null;
  created_at: string;
  events: { event: string; note: string; created_at: string }[];
}

export const legalApi = {
  getCurrentPolicies: (params?: { lang?: string; jurisdiction?: string; audience?: string }) =>
    client.get<{ policies: PolicyVersionDTO[]; language: string; jurisdiction: string; audience: string }>(
      '/legal/policies/current/', { params },
    ),
  getPolicy: (slug: string, params?: { lang?: string; jurisdiction?: string; audience?: string }) =>
    client.get<PolicyVersionDTO>(`/legal/policies/${slug}/`, { params }),
  acceptPolicy: (policy_version_id: number, method = 'signup') =>
    client.post('/legal/policies/accept/', { policy_version_id, method }),
  myAcceptances: () => client.get('/legal/me/acceptances/'),

  getConsent: () => client.get<ConsentState[]>('/legal/consent/'),
  updateConsent: (purpose: string, granted: boolean) =>
    client.put('/legal/consent/', { purpose, granted }),

  getCookieCategories: () => client.get<CookieCategoryDTO[]>('/legal/cookie-categories/'),
  getCookiePreferences: (consent_id?: string) =>
    client.get<CookiePrefsDTO>('/legal/cookie-preferences/', { params: consent_id ? { consent_id } : {} }),
  saveCookiePreferences: (data: CookiePrefsDTO) =>
    client.post<CookiePrefsDTO>('/legal/cookie-preferences/', data),

  listPrivacyRequests: () => client.get<PrivacyRequestDTO[]>('/legal/privacy-requests/'),
  createPrivacyRequest: (data: { request_type: string; details?: string }) =>
    client.post<PrivacyRequestDTO>('/legal/privacy-requests/', data),
  getPrivacyRequest: (id: number) => client.get<PrivacyRequestDTO>(`/legal/privacy-requests/${id}/`),

  getProcessors: () => client.get('/legal/processors/'),
};

// ── Admin packages and pricing (P13C T8/T9). Staff only: pricing.view and pricing.package.edit ──
export type FeatureValue = boolean | number | string;

export interface PricingFeatureDef {
  id: number;
  key: string;
  name: string;
  name_ar: string;
  value_type: 'bool' | 'int' | 'enum';
  default_value: FeatureValue | null;
  is_active: boolean;
}

export interface PricingPackageRow {
  code: string;
  name: string;
  name_ar: string;
  kind: string;
  badge: string;
  sort_order: number;
  latest_version: number;
  latest_status: PackageVersionStatus;
  active_version: number | null;
  versions: number;
}

export type PackageVersionStatus = 'draft' | 'active' | 'archived';
export type PriceInterval = 'monthly' | 'quarterly' | 'annual' | 'one_time';

export interface PricingPrice {
  id?: number;
  interval: PriceInterval;
  amount_minor: number;
  student_amount_minor: number | null;
  valid_from?: string;
}

export interface PricingVersion {
  id: number;
  code: string;
  version: number;
  status: PackageVersionStatus;
  name: string;
  name_ar: string;
  kind: string;
  badge: string;
  features: { key: string; value: FeatureValue }[];
  prices: PricingPrice[];
  // The open publish approval of a draft, or null.
  publish_request?: { id: number; status: 'pending' | 'approved'; requested_by: number } | null;
}

export interface PricingCompare {
  code: string;
  a: number;
  b: number;
  features: {
    added: { key: string; value: FeatureValue }[];
    removed: { key: string; value: FeatureValue }[];
    changed: { key: string; from: FeatureValue; to: FeatureValue }[];
  };
  prices: {
    added: PricingPrice[];
    removed: PricingPrice[];
    changed: {
      interval: PriceInterval;
      from: { amount_minor: number; student_amount_minor: number | null };
      to: { amount_minor: number; student_amount_minor: number | null };
    }[];
  };
}

export interface PricingPackageCreate {
  code: string;
  name: string;
  name_ar?: string;
  kind?: string;
}

const PRICING_ADMIN = '/pricing/admin';

export const pricingAdminApi = {
  features: () => client.get<PricingFeatureDef[]>(`${PRICING_ADMIN}/features/`),
  packages: () => client.get<PricingPackageRow[]>(`${PRICING_ADMIN}/packages/`),
  versions: (code: string) => client.get<PricingVersion[]>(`${PRICING_ADMIN}/packages/${code}/versions/`),
  compare: (code: string, a: number, b: number) =>
    client.get<PricingCompare>(`${PRICING_ADMIN}/packages/${code}/compare/`, { params: { a, b } }),
  createPackage: (data: PricingPackageCreate) =>
    client.post<PricingVersion>(`${PRICING_ADMIN}/packages/`, data),
  clone: (code: string, from_version?: number) =>
    client.post<PricingVersion>(`${PRICING_ADMIN}/packages/${code}/clone/`, from_version ? { from_version } : {}),
  // A null value removes the row. Draft versions only.
  saveMatrix: (code: string, version: number, values: Record<string, FeatureValue | null>) =>
    client.put<PricingVersion>(`${PRICING_ADMIN}/packages/${code}/versions/${version}/features/`, { values }),
  // Replaces the whole price list. Amounts are whole minor units (piastres).
  savePrices: (code: string, version: number, prices: PricingPrice[]) =>
    client.put<PricingVersion>(`${PRICING_ADMIN}/packages/${code}/versions/${version}/prices/`, { prices }),
  // Asks for approval (202). The version stays a draft until a super admin approves.
  publish: (code: string, version: number, reason: string) =>
    client.post<{ approval_id: number; status: string }>(
      `${PRICING_ADMIN}/packages/${code}/versions/${version}/publish/`,
      { reason },
    ),
  // Super admin only. Approve also activates the version.
  decide: (approvalId: number, approve: boolean, note = '') =>
    client.post<{ approval_id: number; status: string }>(`${PRICING_ADMIN}/approvals/${approvalId}/decide/`, {
      approve,
      note,
    }),
};

// E0-2: real counts for public pages (cached on the server for 10 minutes).
export interface PublicCounters { courses: number; cards: number; categories: number }
export const publicApi = {
  counters: () => client.get<PublicCounters>('/public/counters/').then((r) => r.data),
};
