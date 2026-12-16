import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import type { ReactElement } from 'react';
import AdminRoadmaps from './AdminRoadmaps';
import AdminLearningPaths from './AdminLearningPaths';
import AdminContentStandards from './AdminContentStandards';
import AdminLeaderboardAnalytics from './AdminLeaderboardAnalytics';

// AR7a: the four admin pages read their text from the real ar7a side files.
const lang = vi.hoisted(() => ({ current: 'en' }));
vi.mock('react-i18next', async () => {
  const en = (await import('@/i18n/modules/ar7a.en.json')).default as Record<string, unknown>;
  const ar = (await import('@/i18n/modules/ar7a.ar.json')).default as Record<string, unknown>;
  const look = (tree: Record<string, unknown>, key: string) =>
    key.split('.').reduce<unknown>((n, p) => (n && typeof n === 'object' ? (n as Record<string, unknown>)[p] : undefined), tree);
  return {
    useTranslation: () => ({
      t: (k: string, vars?: Record<string, string>) => {
        const v = look(lang.current === 'ar' ? ar : en, k);
        if (typeof v !== 'string') return k;
        return v.replace(/\{\{(\w+)\}\}/g, (_m, name) => String(vars?.[name] ?? ''));
      },
      i18n: { language: lang.current, dir: () => (lang.current === 'ar' ? 'rtl' : 'ltr') },
    }),
  };
});
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { is_staff: true, is_superuser: true }, isLoading: false, isAuthenticated: true }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }));

const get = vi.fn();
vi.mock('@/api/client', () => ({
  default: { get: (...a: unknown[]) => get(...a), post: vi.fn(), patch: vi.fn(), put: vi.fn(), delete: vi.fn() },
}));

const analytics = {
  period: 'monthly',
  summary: { total_active_users: 4, total_xp_awarded: 12345, total_transactions: 9, total_badges_earned: 2, avg_xp_per_user: 225 },
  xp_distribution: { '1-100': 3 },
  top_movers: [{ user_id: 7, username: 'sara', name: 'Sara Ali', xp_gained: 500, level: 5 }],
  xp_by_source: [{ source: 'lesson', total: 400, count: 8 }],
};
const goal = {
  id: 1, title: 'Data Analyst', title_ar: 'محلل بيانات', slug: 'da', color_hex: '#000', difficulty_level: 'beginner',
  avg_timeline_months: 6, user_count: 12, active: true,
};
const path = {
  id: 2, user: 1, user_email: 'a@b.c', title: 'Path one', title_ar: 'مسار أول', total_courses: 3, total_hours: 8,
  is_active: true, is_accepted: true, progress_percentage: 42.4, path_type: 'fast_track',
};
const standard = {
  id: 3, domain_name: 'Medicine', min_sources_per_course: 5, min_cards_per_course: 20, min_quality_score: 80,
  min_learning_outcomes: 4, require_peer_review: true, max_ai_temperature: 0.3, required_minimum_tier: 'primary', notes: '',
};

function renderPage(el: ReactElement) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{el}</MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  get.mockReset();
  lang.current = 'ar';
  get.mockImplementation(async (url: string) => {
    if (url.includes('leaderboard')) return { data: analytics };
    if (url.includes('/careers/admin/goals')) return { data: [goal] };
    if (url.includes('/admin/learning-paths') || url.includes('learning-path')) return { data: [path] };
    if (url.includes('/knowledge/standards')) return { data: [standard] };
    return { data: [] };
  });
});

describe('AR7a pages in Arabic', () => {
  it('Roadmaps shows Arabic labels, Arabic goal name, level and months', async () => {
    renderPage(<AdminRoadmaps />);
    expect(await screen.findByText('محلل بيانات')).toBeTruthy();
    expect(screen.getAllByText('خرائط الطريق المهنية').length).toBeGreaterThan(0);
    expect(screen.getByText('مبتدئ')).toBeTruthy();
    expect(screen.getByText('6 شهر')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'تعطيل محلل بيانات' })).toBeTruthy();
  });

  it('LearningPaths shows type, hours, progress and named buttons', async () => {
    renderPage(<AdminLearningPaths />);
    expect(await screen.findByText('مسار أول')).toBeTruthy();
    expect(screen.getByText('المسار السريع')).toBeTruthy();
    expect(screen.getByText('8 ساعة')).toBeTruthy();
    expect(screen.getByText('42%')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'حذف مسار أول' })).toBeTruthy();
  });

  it('ContentStandards shows Arabic field labels and the tier', async () => {
    renderPage(<AdminContentStandards />);
    expect(await screen.findByText('Medicine')).toBeTruthy();
    expect(screen.getByText('مراجعة الأقران')).toBeTruthy();
    expect(screen.getByText('الحد الأدنى للجودة:')).toBeTruthy();
    expect(screen.getByText('80%')).toBeTruthy();
    expect(screen.getByText('أولى')).toBeTruthy();
  });

  it('LeaderboardAnalytics shows Arabic labels, level and XP amount', async () => {
    renderPage(<AdminLeaderboardAnalytics />);
    await waitFor(() => expect(screen.getByText('Sara Ali')).toBeTruthy());
    expect(screen.getAllByText('تحليلات المتصدرين').length).toBeGreaterThan(0);
    expect(screen.getByText('المستوى 5')).toBeTruthy();
    expect(screen.getByText('+500 نقطة خبرة')).toBeTruthy();
    expect(screen.getByText('12,345')).toBeTruthy();
  });

  it('Roadmaps still shows English text in English', async () => {
    lang.current = 'en';
    renderPage(<AdminRoadmaps />);
    expect(await screen.findByText('Data Analyst')).toBeTruthy();
    expect(screen.getByText('6 months')).toBeTruthy();
  });
});
