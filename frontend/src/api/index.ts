import client from './client';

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

export interface CourseDetail extends CourseListItem {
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
  details: Record<string, any>;
  points: number;
  order: number;
  is_preview: boolean;
  is_revealed?: boolean;
  is_completed?: boolean;
  user_answer?: any;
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

// --- API functions ---

export const coursesApi = {
  fetchAll: (params?: Record<string, any>) =>
    client.get<PaginatedResponse<CourseListItem>>('/courses/', { params }),

  fetchBySlug: (slug: string) =>
    client.get<CourseDetail>(`/courses/${slug}/`),

  fetchContent: (slug: string) =>
    client.get<CourseContent>(`/courses/${slug}/content/`),

  fetchPreview: (slug: string) =>
    client.get<CardType[]>(`/courses/${slug}/preview/`),

  enroll: (slug: string) =>
    client.post<Enrollment>(`/courses/${slug}/enroll/`),

  fetchReviews: (slug: string, params?: Record<string, any>) =>
    client.get<PaginatedResponse<Review>>(`/courses/${slug}/reviews/`, { params }),
};

export const categoriesApi = {
  fetchAll: () => client.get<CourseCategory[]>('/categories/'),
};

export const cardsApi = {
  reveal: (cardId: number) =>
    client.post<CardActionResponse>(`/cards/${cardId}/reveal/`),

  complete: (cardId: number, userAnswer: any) =>
    client.post<CardActionResponse>(`/cards/${cardId}/complete/`, { user_answer: userAnswer }),
};

export const enrollmentsApi = {
  fetchMyCourses: () =>
    client.get<PaginatedResponse<Enrollment>>('/enrollments/my-courses/'),

  fetchMyProgress: () =>
    client.get<DashboardStats>('/my-progress/'),
};

export const reviewsApi = {
  create: (data: { course: number; rating: number; review_text: string }) =>
    client.post<Review>('/reviews/', data),
};

export const authApi = {
  login: (email: string, password: string) =>
    client.post('/auth/login', { email, password }),

  register: (data: { email: string; password1: string; password2: string; first_name: string; last_name: string }) =>
    client.post('/auth/register/', data),

  logout: () => client.post('/auth/logout'),

  getUser: () => client.get('/auth/user/'),

  refreshToken: () => client.post('/auth/token/refresh/'),
};
