import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import { toast } from 'sonner';
import { useAuth } from '@/contexts/AuthContext';
import SEO from '@/components/SEO';
import client from '@/api/client';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { DirIcon } from '@/components/ui/DirIcon';
import { Bdi } from '@/components/ui/Bdi';
import { fmtDate, fmtNumber } from '@/lib/formatAdmin';
import {
  BookOpen,
  Sparkles,
  ClipboardList,
  CheckCircle,
  XCircle,
  Eye,
  EyeOff,
  ExternalLink,
  ArrowLeft,
  Loader2,
  FileText,
  Clock,
  Send,
  Layers,
} from 'lucide-react';
import { Slider } from '@/components/ui/slider';

// Types
interface Course {
  id: number;
  title: string;
  slug: string;
  status: string;
  difficulty: string;
  category: string;
  total_cards: number;
  total_points: number;
  created_at: string;
  is_published: boolean;
  learning_mode: 'browse' | 'guided';
}

interface CourseRequest {
  id: number;
  title: string;
  description: string;
  requested_by: string;
  status: string;
  created_at: string;
  difficulty: string;
  language: string;
}

interface CoursesResponse {
  results: Course[];
  count: number;
  limit?: number;
}

// Constants. Labels come from the side file ar6a.{en,ar}.json (adminCourses.*).
const DIFFICULTY_OPTIONS = ['beginner', 'intermediate', 'advanced'];
const LANGUAGE_OPTIONS = ['ar', 'en'];

const STATUS_COLORS: Record<string, string> = {
  published: 'bg-green-100 text-green-700 border-green-200',
  draft: 'bg-gray-100 text-gray-700 border-gray-200',
  archived: 'bg-slate-200 text-slate-700 border-slate-300',
  pending: 'bg-amber-100 text-amber-700 border-amber-200',
  approved: 'bg-blue-100 text-blue-700 border-blue-200',
  rejected: 'bg-red-100 text-red-700 border-red-200',
  processing: 'bg-purple-100 text-purple-700 border-purple-200',
  completed: 'bg-green-100 text-green-700 border-green-200',
  failed: 'bg-red-100 text-red-700 border-red-200',
};

const DIFFICULTY_COLORS: Record<string, string> = {
  beginner: 'bg-green-50 text-green-700 border-green-200',
  intermediate: 'bg-amber-50 text-amber-700 border-amber-200',
  advanced: 'bg-red-50 text-red-700 border-red-200',
};

// Stat Card Component
function StatCard({
  title,
  value,
  icon: Icon,
  color,
}: {
  title: string;
  value: string;
  icon: React.ElementType;
  color: string;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
    >
      <Card>
        <CardContent className="pt-6">
          <div className="flex items-start justify-between">
            <div>
              <p className="text-sm font-medium text-gray-500 dark:text-gray-400">{title}</p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white mt-1">
                <Bdi>{value}</Bdi>
              </p>
            </div>
            <div className={`p-3 rounded-lg ${color}`}>
              <Icon className="w-5 h-5" />
            </div>
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}

// Loading Skeleton
function LoadingSkeleton() {
  return (
    <div className="container mx-auto px-4 py-8">
      <div className="animate-pulse">
        <div className="h-8 bg-gray-200 dark:bg-gray-700 rounded w-48 mb-2" />
        <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-64 mb-8" />
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          {[1, 2, 3, 4].map(i => (
            <div key={i} className="h-24 bg-gray-200 dark:bg-gray-700 rounded-lg" />
          ))}
        </div>
        <div className="h-96 bg-gray-200 dark:bg-gray-700 rounded-lg" />
      </div>
    </div>
  );
}

// Empty State
function EmptyState({ message, icon: Icon }: { message: string; icon: React.ElementType }) {
  return (
    <div className="py-16 text-center">
      <Icon className="w-12 h-12 text-gray-300 dark:text-gray-600 mx-auto mb-4" />
      <p className="text-gray-500 dark:text-gray-400">{message}</p>
    </div>
  );
}

export default function AdminCourses() {
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const { user, isLoading: authLoading } = useAuth();
  const queryClient = useQueryClient();

  // AI Generation form state
  const [genForm, setGenForm] = useState({
    title: '',
    description: '',
    difficulty: 'intermediate',
    language: 'ar',
    target_card_count: 40,
  });

  const isAdmin = user?.is_staff || user?.is_superuser;

  // Fetch courses
  const { data: coursesData, isLoading: coursesLoading } = useQuery({
    queryKey: ['admin-courses'],
    queryFn: async () => {
      // Staff list: every course, drafts included (the public /courses/ list shows published only).
      const res = await client.get<CoursesResponse>('/admin/courses/');
      return res.data;
    },
    enabled: !!isAdmin,
  });

  // Fetch course requests
  const { data: requests = [], isLoading: requestsLoading } = useQuery({
    queryKey: ['admin-course-requests'],
    queryFn: async () => {
      const res = await client.get<CourseRequest[]>('/courses/requests/');
      return res.data;
    },
    enabled: !!isAdmin,
  });

  // Toggle publish mutation
  const togglePublishMutation = useMutation({
    mutationFn: ({ id, is_published }: { id: number; is_published: boolean }) =>
      client.post(`/admin/courses/${id}/status/`, { status: is_published ? 'published' : 'draft' }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-courses'] });
      toast.success(t('adminCourses.toast.statusUpdated'));
    },
    onError: (err: unknown) => {
      const r = (err as { response?: { status?: number; data?: { code?: string } } })?.response;
      if (r?.data?.code === 'archived') {
        toast.error(t('adminCourses.toast.archived'));
        return;
      }
      toast.error(r?.status === 403
        ? t('adminCourses.toast.needEdit')
        : t('adminCourses.toast.statusFailed'));
    },
  });

  // Learning mode (browse / guided), same write right as publishing
  const learningModeMutation = useMutation({
    mutationFn: ({ id, learning_mode }: { id: number; learning_mode: 'browse' | 'guided' }) =>
      client.patch(`/admin/courses/${id}/learning-mode/`, { learning_mode }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-courses'] });
      toast.success(t('adminCourses.toast.modeUpdated'));
    },
    onError: (err: unknown) => {
      const forbidden = (err as { response?: { status?: number } })?.response?.status === 403;
      toast.error(forbidden
        ? t('adminCourses.toast.needEdit')
        : t('adminCourses.toast.modeFailed'));
    },
  });

  // AI generation mutation
  const generateMutation = useMutation({
    mutationFn: (data: typeof genForm) =>
      client.post('/courses/admin/generate/', data),
    onSuccess: () => {
      toast.success(t('adminCourses.toast.generationStarted'));
      setGenForm({
        title: '',
        description: '',
        difficulty: 'intermediate',
        language: 'ar',
        target_card_count: 40,
      });
      queryClient.invalidateQueries({ queryKey: ['admin-course-requests'] });
    },
    onError: () => {
      toast.error(t('adminCourses.toast.generationFailed'));
    },
  });

  // Approve request mutation
  const approveMutation = useMutation({
    mutationFn: (id: number) =>
      client.post(`/courses/requests/${id}/approve/`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-course-requests'] });
      toast.success(t('adminCourses.toast.approved'));
    },
    onError: () => {
      toast.error(t('adminCourses.toast.approveFailed'));
    },
  });

  // Reject request mutation
  const rejectMutation = useMutation({
    mutationFn: (id: number) =>
      client.post(`/courses/requests/${id}/reject/`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-course-requests'] });
      toast.success(t('adminCourses.toast.rejected'));
    },
    onError: () => {
      toast.error(t('adminCourses.toast.rejectFailed'));
    },
  });

  // Auth guards
  if (authLoading) return <LoadingSkeleton />;
  if (!isAdmin) {
    navigate('/');
    return null;
  }

  const courses = coursesData?.results || [];
  const totalCourses = coursesData?.count || courses.length;
  const publishedCourses = courses.filter(c => c.is_published).length;
  const draftCourses = courses.filter(c => !c.is_published).length;
  const pendingRequests = requests.filter(r => r.status === 'pending').length;

  // Static keys on purpose (the gate and the parity test can see them). Unknown values show as sent.
  const difficultyLabel = (value: string) => {
    if (value === 'beginner') return t('adminCourses.difficulty.beginner');
    if (value === 'intermediate') return t('adminCourses.difficulty.intermediate');
    if (value === 'advanced') return t('adminCourses.difficulty.advanced');
    return value;
  };
  const languageLabel = (value: string) => {
    if (value === 'ar') return t('adminCourses.language.ar');
    if (value === 'en') return t('adminCourses.language.en');
    return value;
  };

  const requestStatusLabel = (value: string) => {
    if (value === 'pending') return t('adminCourses.requests.statusPending');
    if (value === 'approved') return t('adminCourses.requests.statusApproved');
    if (value === 'rejected') return t('adminCourses.requests.statusRejected');
    return value;
  };

  const handleGenerate = (e: React.FormEvent) => {
    e.preventDefault();
    if (!genForm.title.trim()) {
      toast.error(t('adminCourses.toast.titleRequired'));
      return;
    }
    generateMutation.mutate(genForm);
  };

  const thStart = 'text-start py-3 px-4 font-semibold text-gray-700 dark:text-gray-300';

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO
        title={t('adminCourses.title')}
        description={t('adminCourses.seoDescription')}
        url="/admin/courses"
      />

      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-8"
      >
        <button
          onClick={() => navigate('/admin')}
          className="flex items-center gap-2 text-teal-600 hover:text-teal-700 mb-3"
        >
          <DirIcon><ArrowLeft className="w-4 h-4" /></DirIcon>
          {t('adminCourses.back')}
        </button>
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white flex items-center gap-2">
          <BookOpen className="w-8 h-8 text-teal-600" />
          {t('adminCourses.title')}
        </h1>
        <p className="text-gray-600 dark:text-gray-400 mt-1">
          {t('adminCourses.subtitle')}
        </p>
      </motion.div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatCard
          title={t('adminCourses.stats.total')}
          value={fmtNumber(totalCourses, lang)}
          icon={BookOpen}
          color="bg-teal-50 text-teal-600"
        />
        <StatCard
          title={t('adminCourses.stats.published')}
          value={fmtNumber(publishedCourses, lang)}
          icon={Eye}
          color="bg-green-50 text-green-600"
        />
        <StatCard
          title={t('adminCourses.stats.drafts')}
          value={fmtNumber(draftCourses, lang)}
          icon={FileText}
          color="bg-gray-100 text-gray-600"
        />
        <StatCard
          title={t('adminCourses.stats.pending')}
          value={fmtNumber(pendingRequests, lang)}
          icon={Clock}
          color="bg-amber-50 text-amber-600"
        />
      </div>

      {/* Tabs */}
      <Tabs defaultValue="courses" className="space-y-6">
        <TabsList>
          <TabsTrigger value="courses">
            {t('adminCourses.tabs.all')}
          </TabsTrigger>
          <TabsTrigger value="generate">
            {t('adminCourses.tabs.generate')}
          </TabsTrigger>
          <TabsTrigger value="requests">
            {t('adminCourses.tabs.requests')}
            {pendingRequests > 0 && (
              <Badge className="ms-2 bg-amber-100 text-amber-700 border-amber-200">
                <Bdi>{fmtNumber(pendingRequests, lang)}</Bdi>
              </Badge>
            )}
          </TabsTrigger>
        </TabsList>

        {/* All Courses Tab */}
        <TabsContent value="courses">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 0.3 }}
          >
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Layers className="w-5 h-5 text-teal-600" />
                  {t('adminCourses.tabs.all')}
                </CardTitle>
              </CardHeader>
              <CardContent>
                {coursesLoading ? (
                  <div className="py-12 text-center">
                    <Loader2 className="w-8 h-8 animate-spin mx-auto text-teal-600 mb-2" />
                    <p className="text-gray-500">{t('adminCourses.loading')}</p>
                  </div>
                ) : courses.length === 0 ? (
                  <EmptyState
                    message={t('adminCourses.list.empty')}
                    icon={BookOpen}
                  />
                ) : (
                  <div className="overflow-x-auto">
                    {coursesData && coursesData.count > courses.length && (
                      <p role="status" className="px-4 pb-2 text-sm text-muted-foreground" data-testid="courses-cap">
                        {t('adminCourses.list.capped', {
                          shown: fmtNumber(courses.length, lang),
                          total: fmtNumber(coursesData.count, lang),
                        })}
                      </p>
                    )}
                    <table className="w-full">
                      <thead>
                        <tr className="border-b border-gray-200 dark:border-gray-700">
                          <th className={thStart}>{t('adminCourses.cols.title')}</th>
                          <th className={thStart}>{t('adminCourses.cols.status')}</th>
                          <th className={thStart}>{t('adminCourses.cols.difficulty')}</th>
                          <th className="text-center py-3 px-4 font-semibold text-gray-700 dark:text-gray-300">
                            {t('adminCourses.cols.cards')}
                          </th>
                          <th className={thStart}>{t('adminCourses.cols.learningMode')}</th>
                          <th className={thStart}>{t('adminCourses.cols.created')}</th>
                          <th className="text-center py-3 px-4 font-semibold text-gray-700 dark:text-gray-300">
                            {t('adminCourses.cols.actions')}
                          </th>
                        </tr>
                      </thead>
                      <tbody>
                        {courses.map((course) => (
                          <motion.tr
                            key={course.id}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            className="border-b border-gray-100 dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800/50"
                          >
                            <td className="py-3 px-4">
                              <span className="font-medium text-gray-900 dark:text-white">
                                <Bdi>{course.title}</Bdi>
                              </span>
                              {course.category && (
                                <span className="block text-xs text-gray-500 mt-0.5">
                                  <Bdi>{course.category}</Bdi>
                                </span>
                              )}
                            </td>
                            <td className="py-3 px-4">
                              <Badge
                                variant="outline"
                                className={STATUS_COLORS[course.status === 'archived' ? 'archived' : course.is_published ? 'published' : 'draft']}
                              >
                                {course.status === 'archived'
                                  ? t('adminCourses.status.archived')
                                  : course.is_published
                                    ? t('adminCourses.status.published')
                                    : t('adminCourses.status.draft')}
                              </Badge>
                            </td>
                            <td className="py-3 px-4">
                              <Badge
                                variant="outline"
                                className={DIFFICULTY_COLORS[course.difficulty] || ''}
                              >
                                {difficultyLabel(course.difficulty)}
                              </Badge>
                            </td>
                            <td className="py-3 px-4 text-center text-gray-700 dark:text-gray-300">
                              <Bdi>{fmtNumber(course.total_cards, lang)}</Bdi>
                            </td>
                            <td className="py-3 px-4">
                              <select
                                aria-label={t('adminCourses.mode.aria', { title: course.title })}
                                className="rounded-md border border-input bg-background px-2 py-1 text-sm"
                                value={course.learning_mode}
                                disabled={learningModeMutation.isPending}
                                onChange={(e) =>
                                  learningModeMutation.mutate({
                                    id: course.id,
                                    learning_mode: e.target.value as 'browse' | 'guided',
                                  })
                                }
                              >
                                <option value="browse">{t('adminCourses.mode.browse')}</option>
                                <option value="guided">{t('adminCourses.mode.guided')}</option>
                              </select>
                            </td>
                            <td className="py-3 px-4 text-sm text-gray-500">
                              <Bdi>{fmtDate(course.created_at, lang)}</Bdi>
                            </td>
                            <td className="py-3 px-4">
                              <div className="flex items-center justify-center gap-1">
                                {course.status !== 'archived' && (
                                <button
                                  onClick={() =>
                                    togglePublishMutation.mutate({
                                      id: course.id,
                                      is_published: !course.is_published,
                                    })
                                  }
                                  disabled={togglePublishMutation.isPending}
                                  className={`p-2 rounded-lg transition-colors ${
                                    course.is_published
                                      ? 'hover:bg-amber-50 text-amber-600'
                                      : 'hover:bg-green-50 text-green-600'
                                  }`}
                                  title={course.is_published
                                    ? t('adminCourses.actions.unpublish')
                                    : t('adminCourses.actions.publish')}
                                  aria-label={course.is_published
                                    ? t('adminCourses.actions.unpublishAria', { title: course.title })
                                    : t('adminCourses.actions.publishAria', { title: course.title })}
                                >
                                  {course.is_published ? (
                                    <EyeOff className="w-4 h-4" />
                                  ) : (
                                    <Eye className="w-4 h-4" />
                                  )}
                                </button>
                                )}
                                <a
                                  href={`/admin/courses/course/${course.id}/change/`}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="p-2 rounded-lg hover:bg-teal-50 text-teal-600 transition-colors"
                                  title={t('adminCourses.actions.editInDjango')}
                                  aria-label={t('adminCourses.actions.editInDjango')}
                                >
                                  <ExternalLink className="w-4 h-4" />
                                </a>
                              </div>
                            </td>
                          </motion.tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </CardContent>
            </Card>
          </motion.div>
        </TabsContent>

        {/* AI Generation Tab */}
        <TabsContent value="generate">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 0.3 }}
          >
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Sparkles className="w-5 h-5 text-purple-600" />
                  {t('adminCourses.generate.title')}
                </CardTitle>
              </CardHeader>
              <CardContent>
                <form onSubmit={handleGenerate} className="space-y-6 max-w-2xl">
                  {/* Title */}
                  <div>
                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                      {t('adminCourses.generate.courseTitle')}
                    </label>
                    <input
                      type="text"
                      value={genForm.title}
                      onChange={e => setGenForm(f => ({ ...f, title: e.target.value }))}
                      className="w-full border border-gray-300 dark:border-gray-600 rounded-lg px-4 py-2.5 dark:bg-gray-800 focus:ring-2 focus:ring-teal-500 focus:border-transparent outline-none transition-all"
                      placeholder={t('adminCourses.generate.titlePlaceholder')}
                      required
                      dir="auto"
                    />
                  </div>

                  {/* Description */}
                  <div>
                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                      {t('adminCourses.generate.description')}
                    </label>
                    <textarea
                      value={genForm.description}
                      onChange={e => setGenForm(f => ({ ...f, description: e.target.value }))}
                      className="w-full border border-gray-300 dark:border-gray-600 rounded-lg px-4 py-2.5 dark:bg-gray-800 focus:ring-2 focus:ring-teal-500 focus:border-transparent outline-none transition-all"
                      rows={3}
                      placeholder={t('adminCourses.generate.descriptionPlaceholder')}
                      dir="auto"
                    />
                  </div>

                  {/* Difficulty & Language */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                        {t('adminCourses.generate.difficulty')}
                      </label>
                      <select
                        value={genForm.difficulty}
                        onChange={e => setGenForm(f => ({ ...f, difficulty: e.target.value }))}
                        className="w-full border border-gray-300 dark:border-gray-600 rounded-lg px-4 py-2.5 dark:bg-gray-800 focus:ring-2 focus:ring-teal-500 focus:border-transparent outline-none transition-all"
                      >
                        {DIFFICULTY_OPTIONS.map(opt => (
                          <option key={opt} value={opt}>
                            {difficultyLabel(opt)}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                        {t('adminCourses.generate.language')}
                      </label>
                      <select
                        value={genForm.language}
                        onChange={e => setGenForm(f => ({ ...f, language: e.target.value }))}
                        className="w-full border border-gray-300 dark:border-gray-600 rounded-lg px-4 py-2.5 dark:bg-gray-800 focus:ring-2 focus:ring-teal-500 focus:border-transparent outline-none transition-all"
                      >
                        {LANGUAGE_OPTIONS.map(opt => (
                          <option key={opt} value={opt}>
                            {languageLabel(opt)}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>

                  {/* Target Card Count Slider */}
                  <div>
                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                      {t('adminCourses.generate.targetCards')}:
                      <span className="text-teal-600 font-bold ms-2">
                        <Bdi>{fmtNumber(genForm.target_card_count, lang)}</Bdi>
                      </span>
                    </label>
                    <Slider
                      value={[genForm.target_card_count]}
                      onValueChange={(value) => setGenForm(f => ({ ...f, target_card_count: value[0] }))}
                      min={30}
                      max={60}
                      step={5}
                      className="w-full"
                    />
                    <div className="flex justify-between text-xs text-gray-400 mt-1">
                      <span><Bdi>{fmtNumber(30, lang)}</Bdi></span>
                      <span><Bdi>{fmtNumber(60, lang)}</Bdi></span>
                    </div>
                  </div>

                  {/* Submit */}
                  <button
                    type="submit"
                    disabled={generateMutation.isPending}
                    className="inline-flex items-center gap-2 px-6 py-2.5 bg-teal-600 text-white rounded-lg hover:bg-teal-700 disabled:opacity-50 disabled:cursor-not-allowed font-medium transition-colors"
                  >
                    {generateMutation.isPending ? (
                      <>
                        <Loader2 className="w-4 h-4 animate-spin" />
                        {t('adminCourses.generate.generating')}
                      </>
                    ) : (
                      <>
                        <DirIcon><Send className="w-4 h-4" /></DirIcon>
                        {t('adminCourses.generate.start')}
                      </>
                    )}
                  </button>
                </form>
              </CardContent>
            </Card>
          </motion.div>
        </TabsContent>

        {/* Requests Queue Tab */}
        <TabsContent value="requests">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            transition={{ duration: 0.3 }}
          >
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <ClipboardList className="w-5 h-5 text-amber-600" />
                  {t('adminCourses.requests.title')}
                </CardTitle>
              </CardHeader>
              <CardContent>
                {requestsLoading ? (
                  <div className="py-12 text-center">
                    <Loader2 className="w-8 h-8 animate-spin mx-auto text-teal-600 mb-2" />
                    <p className="text-gray-500">{t('adminCourses.loading')}</p>
                  </div>
                ) : requests.length === 0 ? (
                  <EmptyState
                    message={t('adminCourses.requests.empty')}
                    icon={ClipboardList}
                  />
                ) : (
                  <div className="space-y-4">
                    {requests.map((request) => (
                      <motion.div
                        key={request.id}
                        initial={{ opacity: 0, x: -10 }}
                        animate={{ opacity: 1, x: 0 }}
                        className="border border-gray-200 dark:border-gray-700 rounded-lg p-4 hover:shadow-sm transition-shadow"
                      >
                        <div className="flex items-start justify-between gap-4">
                          <div className="flex-1 min-w-0">
                            <div className="flex items-center gap-2 mb-1">
                              <h3 className="font-semibold text-gray-900 dark:text-white truncate">
                                <Bdi>{request.title}</Bdi>
                              </h3>
                              <Badge
                                variant="outline"
                                className={STATUS_COLORS[request.status] || ''}
                              >
                                <Bdi>{requestStatusLabel(request.status)}</Bdi>
                              </Badge>
                            </div>
                            {request.description && (
                              <p className="text-sm text-gray-600 dark:text-gray-400 mb-2 line-clamp-2" dir="auto">
                                {request.description}
                              </p>
                            )}
                            <div className="flex items-center gap-4 text-xs text-gray-500">
                              {request.requested_by && (
                                <span>{t('adminCourses.requests.by')}: <Bdi>{request.requested_by}</Bdi></span>
                              )}
                              {request.difficulty && (
                                <Badge variant="outline" className={DIFFICULTY_COLORS[request.difficulty] || ''}>
                                  {difficultyLabel(request.difficulty)}
                                </Badge>
                              )}
                              {request.language && (
                                <span>{languageLabel(request.language)}</span>
                              )}
                              <span><Bdi>{fmtDate(request.created_at, lang)}</Bdi></span>
                            </div>
                          </div>
                          {request.status === 'pending' && (
                            <div className="flex items-center gap-2 shrink-0">
                              <button
                                onClick={() => approveMutation.mutate(request.id)}
                                disabled={approveMutation.isPending}
                                className="inline-flex items-center gap-1 px-3 py-1.5 bg-green-50 text-green-700 rounded-lg hover:bg-green-100 text-sm font-medium transition-colors disabled:opacity-50"
                                title={t('adminCourses.requests.approve')}
                              >
                                <CheckCircle className="w-4 h-4" />
                                {t('adminCourses.requests.approve')}
                              </button>
                              <button
                                onClick={() => rejectMutation.mutate(request.id)}
                                disabled={rejectMutation.isPending}
                                className="inline-flex items-center gap-1 px-3 py-1.5 bg-red-50 text-red-700 rounded-lg hover:bg-red-100 text-sm font-medium transition-colors disabled:opacity-50"
                                title={t('adminCourses.requests.reject')}
                              >
                                <XCircle className="w-4 h-4" />
                                {t('adminCourses.requests.reject')}
                              </button>
                            </div>
                          )}
                        </div>
                      </motion.div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </motion.div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
