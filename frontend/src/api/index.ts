import client from "./client";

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
  category: number;
  category_name: string;
  difficulty: string;
  pricing_type: string;
  price: string;
  duration_hours: number;
  total_cards: number;
  total_points: number;
  enrollment_count: number;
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
}

export interface CourseDetail extends Omit<CourseListItem, "category"> {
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

/** Card content details structure */
export interface CardDetails {
  question?: string;
  options?: string[];
  correct_answer?: string | number;
  explanation?: string;
  action_type?: string;
  duration?: number;
  resources?: string[];
  [key: string]: string | number | string[] | undefined;
}

/** User answer type for card submissions */
export type UserAnswer =
  | string
  | number
  | Record<string, string | number>
  | null;

export interface CardType {
  id: number;
  card_id: string;
  card_type: "knowledge" | "quiz" | "action" | "discussion" | "power";
  title: string;
  content: string;
  details: CardDetails;
  points: number;
  order: number;
  is_preview: boolean;
  is_revealed?: boolean;
  is_completed?: boolean;
  user_answer?: UserAnswer;
  is_correct?: boolean | null;
}

export interface CourseContent {
  id: number;
  title: string;
  slug: string;
  total_cards: number;
  total_points: number;
  cards: CardType[];
  enrollment: Enrollment | null;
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
}

export interface DashboardStats {
  total_enrollments: number;
  active_courses: number;
  completed_courses: number;
  total_points_earned: number;
}

/** API query parameters type */
export interface QueryParams {
  page?: number;
  page_size?: number;
  search?: string;
  category?: number | string;
  difficulty?: string;
  ordering?: string;
  [key: string]: string | number | undefined;
}

// --- API functions ---

export const coursesApi = {
  fetchAll: (params?: QueryParams) =>
    client.get<PaginatedResponse<CourseListItem>>("/courses/", { params }),

  fetchBySlug: (slug: string) => client.get<CourseDetail>(`/courses/${slug}/`),

  fetchContent: (slug: string) =>
    client.get<CourseContent>(`/courses/${slug}/content/`),

  fetchPreview: (slug: string) =>
    client.get<CardType[]>(`/courses/${slug}/preview/`),

  enroll: (slug: string) => client.post<Enrollment>(`/courses/${slug}/enroll/`),

  fetchReviews: (slug: string, params?: QueryParams) =>
    client.get<PaginatedResponse<Review>>(`/courses/${slug}/reviews/`, {
      params,
    }),
};

export const categoriesApi = {
  fetchAll: () => client.get<CourseCategory[]>("/categories/"),
};

export const cardsApi = {
  reveal: (cardId: number) =>
    client.post<CardActionResponse>(`/cards/${cardId}/reveal/`),

  complete: (cardId: number, userAnswer: UserAnswer) =>
    client.post<CardActionResponse>(`/cards/${cardId}/complete/`, {
      user_answer: userAnswer,
    }),
};

export const enrollmentsApi = {
  fetchMyCourses: () =>
    client.get<PaginatedResponse<Enrollment>>("/enrollments/my-courses/"),

  fetchMyProgress: () => client.get<DashboardStats>("/my-progress/"),
};

export const reviewsApi = {
  create: (data: { course: number; rating: number; review_text: string }) =>
    client.post<Review>("/reviews/", data),
};

export const authApi = {
  login: (email: string, password: string) =>
    client.post("/auth/login", { email, password }),

  register: (data: {
    email: string;
    password1: string;
    password2: string;
    first_name: string;
    last_name: string;
  }) => client.post("/auth/register/", data),

  logout: () => client.post("/auth/logout"),

  getUser: () => client.get("/auth/user/"),

  refreshToken: () => client.post("/auth/token/refresh/"),
};

// Analytics API
/** Activity event data structure */
export interface EventData {
  course_id?: number;
  card_id?: number;
  time_spent?: number;
  [key: string]: string | number | boolean | undefined;
}

export interface ActivityEvent {
  id: number;
  event_type: string;
  event_data: EventData;
  created_at: string;
  course_title?: string;
  points_earned?: number;
}

export interface UserStats {
  total_points: number;
  total_courses: number;
  completed_courses: number;
  current_streak: number;
  longest_streak: number;
  total_time_spent: number;
  badges_earned: number;
  level: number;
}

export const analyticsApi = {
  getMyActivity: (params?: {
    limit?: number;
    offset?: number;
    event_type?: string;
  }) =>
    client.get<PaginatedResponse<ActivityEvent>>("/analytics/my-activity/", {
      params,
    }),

  getMyStats: () => client.get<UserStats>("/analytics/my-stats/"),
};

// AI Coach API
/** Assessment response data */
export interface AssessmentResponses {
  [questionId: string]: string | number | string[];
}

export interface AIAssessmentResult {
  assessment_id: string;
  responses: AssessmentResponses;
  analysis: {
    strengths: string[];
    areas_for_improvement: string[];
    recommended_paths: number[];
    learning_style: string;
  };
  created_at: string;
}

export interface PathRecommendation {
  id: number;
  title: string;
  description: string;
  match_score: number;
  reason: string;
  estimated_duration: string;
  skills_covered: string[];
}

export interface TutorHelpResponse {
  help_id: string;
  question: string;
  answer: string;
  related_resources: {
    type: string;
    title: string;
    url: string;
  }[];
  follow_up_questions: string[];
}

export interface DetailedAnalysis {
  strengths?: string[];
  weaknesses?: string[];
  suggestions?: string[];
  score_breakdown?: Record<string, number>;
  [key: string]:
    | string
    | number
    | string[]
    | Record<string, number>
    | undefined;
}

export interface SubmissionEvaluation {
  evaluation_id: string;
  submission_id: string;
  score: number;
  feedback: string;
  detailed_analysis: DetailedAnalysis;
  suggestions: string[];
  evaluated_at: string;
}

export const aiCoachApi = {
  analyzeAssessment: (assessmentId: string, responses: AssessmentResponses) =>
    client.post<AIAssessmentResult>("/ai-coach/assessments/analyze/", {
      assessment_id: assessmentId,
      responses,
    }),

  getPathRecommendation: (params?: { limit?: number }) =>
    client.get<PathRecommendation[]>("/ai-coach/recommendations/", { params }),

  getTutorHelp: (question: string, context?: EventData) =>
    client.post<TutorHelpResponse>("/ai-coach/tutor/help/", {
      question,
      context,
    }),

  evaluateSubmission: (submissionId: string, content: string, type: string) =>
    client.post<SubmissionEvaluation>("/ai-coach/submissions/evaluate/", {
      submission_id: submissionId,
      content,
      type,
    }),
};

// Badge Progress API
export interface BadgeProgress {
  id: number;
  badge: {
    id: number;
    name: string;
    description: string;
    icon: string;
    rarity: string;
    points: number;
  };
  progress_percentage: number;
  requirements_met: number;
  total_requirements: number;
  earned_at: string | null;
  is_unlocked: boolean;
}

export const badgeProgressApi = {
  getBadgeProgress: () =>
    client.get<BadgeProgress[]>("/gamification/badges/progress/"),
};

// Certificate API
export interface Certificate {
  id: number;
  certificate_id: string;
  verification_code: string;
  course: number;
  course_title: string;
  course_slug: string;
  user: number;
  user_name: string;
  enrollment: number;
  score: number;
  max_score: number;
  percentage: number;
  xp_earned: number;
  issued_at: string;
  status: "active" | "revoked";
  verification_url: string;
  download_url: string;
}

export interface CertificateVerification {
  valid: boolean;
  certificate: {
    certificate_id: string;
    user_name: string;
    course_title: string;
    issued_at: string;
    score: number;
    max_score: number;
    percentage: number;
    xp_earned: number;
    status: "active" | "revoked";
  } | null;
  message: string;
}

export const certificatesApi = {
  getMyCertificates: () =>
    client.get<Certificate[]>("/courses/certificates/my-certificates/"),

  getCertificate: (certificateId: string) =>
    client.get<Certificate>(`/courses/certificates/${certificateId}/`),

  verifyCertificate: (code: string) =>
    client.get<CertificateVerification>(
      `/courses/certificates/verify/${code}/`,
    ),

  downloadCertificate: (certificateId: string) =>
    client.get(`/courses/certificates/${certificateId}/download/`, {
      responseType: "blob",
    }),
};
