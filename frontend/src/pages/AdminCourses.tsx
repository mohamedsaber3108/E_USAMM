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

// Constants
const DIFFICULTY_OPTIONS = [
  { value: 'beginner', label: 'Beginner', label_ar: 'مبتدئ' },
  { value: 'intermediate', label: 'Intermediate', label_ar: 'متوسط' },
  { value: 'advanced', label: 'Advanced', label_ar: 'متقدم' },
];

const LANGUAGE_OPTIONS = [
  { value: 'ar', label: 'Arabic', label_ar: 'العربية' },
  { value: 'en', label: 'English', label_ar: 'الإنجليزية' },
];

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
  value: number;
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
              <p className="text-2xl font-bold text-gray-900 dark:text-white mt-1">{value}</p>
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
  const { i18n } = useTranslation();
  const { user, isLoading: authLoading } = useAuth();
  const queryClient = useQueryClient();
  const isAr = i18n.language === 'ar';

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
      toast.success(isAr ? 'تم تحديث حالة الدورة' : 'Course status updated');
    },
    onError: (err: unknown) => {
      const r = (err as { response?: { status?: number; data?: { code?: string } } })?.response;
      if (r?.data?.code === 'archived') {
        toast.error(isAr ? 'الدورة مؤرشفة. أعدها من لوحة إدارة Django.' : 'This course is archived. Restore it in the Django admin.');
        return;
      }
      toast.error(r?.status === 403
        ? (isAr ? 'تحتاج صلاحية تعديل الدورات.' : 'You need the course edit permission.')
        : (isAr ? 'فشل تحديث الحالة' : 'Failed to update status'));
    },
  });

  // Learning mode (browse / guided), same write right as publishing
  const learningModeMutation = useMutation({
    mutationFn: ({ id, learning_mode }: { id: number; learning_mode: 'browse' | 'guided' }) =>
      client.patch(`/admin/courses/${id}/learning-mode/`, { learning_mode }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-courses'] });
      toast.success(isAr ? 'تم تحديث طريقة التعلّم' : 'Learning mode updated');
    },
    onError: (err: unknown) => {
      const forbidden = (err as { response?: { status?: number } })?.response?.status === 403;
      toast.error(forbidden
        ? (isAr ? 'تحتاج صلاحية تعديل الدورات.' : 'You need the course edit permission.')
        : (isAr ? 'فشل تحديث طريقة التعلّم' : 'Failed to update the learning mode'));
    },
  });

  // AI generation mutation
  const generateMutation = useMutation({
    mutationFn: (data: typeof genForm) =>
      client.post('/courses/admin/generate/', data),
    onSuccess: () => {
      toast.success(
        isAr
          ? 'تم بدء توليد الدورة بنجاح! سيتم إشعارك عند الانتهاء.'
          : 'Course generation started! You will be notified when complete.'
      );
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
      toast.error(
        isAr ? 'فشل بدء عملية التوليد' : 'Failed to start generation'
      );
    },
  });

  // Approve request mutation
  const approveMutation = useMutation({
    mutationFn: (id: number) =>
      client.post(`/courses/requests/${id}/approve/`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-course-requests'] });
      toast.success(isAr ? 'تمت الموافقة على الطلب' : 'Request approved');
    },
    onError: () => {
      toast.error(isAr ? 'فشلت الموافقة' : 'Failed to approve');
    },
  });

  // Reject request mutation
  const rejectMutation = useMutation({
    mutationFn: (id: number) =>
      client.post(`/courses/requests/${id}/reject/`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-course-requests'] });
      toast.success(isAr ? 'تم رفض الطلب' : 'Request rejected');
    },
    onError: () => {
      toast.error(isAr ? 'فشل الرفض' : 'Failed to reject');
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

  const handleGenerate = (e: React.FormEvent) => {
    e.preventDefault();
    if (!genForm.title.trim()) {
      toast.error(isAr ? 'العنوان مطلوب' : 'Title is required');
      return;
    }
    generateMutation.mutate(genForm);
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO
        title={isAr ? 'إدارة الدورات' : 'Course Management'}
        description="Admin course management and AI generation"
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
          <ArrowLeft className="w-4 h-4" />
          {isAr ? 'لوحة التحكم' : 'Admin Dashboard'}
        </button>
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white flex items-center gap-2">
          <BookOpen className="w-8 h-8 text-teal-600" />
          {isAr ? 'إدارة الدورات' : 'Course Management'}
        </h1>
        <p className="text-gray-600 dark:text-gray-400 mt-1">
          {isAr
            ? 'إدارة الدورات وتوليد المحتوى بالذكاء الاصطناعي'
            : 'Manage courses and AI-powered content generation'}
        </p>
      </motion.div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <StatCard
          title={isAr ? 'إجمالي الدورات' : 'Total Courses'}
          value={totalCourses}
          icon={BookOpen}
          color="bg-teal-50 text-teal-600"
        />
        <StatCard
          title={isAr ? 'منشورة' : 'Published'}
          value={publishedCourses}
          icon={Eye}
          color="bg-green-50 text-green-600"
        />
        <StatCard
          title={isAr ? 'مسودات' : 'Drafts'}
          value={draftCourses}
          icon={FileText}
          color="bg-gray-100 text-gray-600"
        />
        <StatCard
          title={isAr ? 'طلبات معلقة' : 'Pending Requests'}
          value={pendingRequests}
          icon={Clock}
          color="bg-amber-50 text-amber-600"
        />
      </div>

      {/* Tabs */}
      <Tabs defaultValue="courses" className="space-y-6">
        <TabsList>
          <TabsTrigger value="courses">
            {isAr ? 'جميع الدورات' : 'All Courses'}
          </TabsTrigger>
          <TabsTrigger value="generate">
            {isAr ? 'التوليد بالذكاء الاصطناعي' : 'AI Generation'}
          </TabsTrigger>
          <TabsTrigger value="requests">
            {isAr ? 'قائمة الطلبات' : 'Requests Queue'}
            {pendingRequests > 0 && (
              <Badge className="ms-2 bg-amber-100 text-amber-700 border-amber-200">
                {pendingRequests}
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
                  {isAr ? 'جميع الدورات' : 'All Courses'}
                </CardTitle>
              </CardHeader>
              <CardContent>
                {coursesLoading ? (
                  <div className="py-12 text-center">
                    <Loader2 className="w-8 h-8 animate-spin mx-auto text-teal-600 mb-2" />
                    <p className="text-gray-500">{isAr ? 'جاري التحميل...' : 'Loading...'}</p>
                  </div>
                ) : courses.length === 0 ? (
                  <EmptyState
                    message={isAr ? 'لا توجد دورات بعد' : 'No courses yet'}
                    icon={BookOpen}
                  />
                ) : (
                  <div className="overflow-x-auto">
                    {coursesData && coursesData.count > courses.length && (
                      <p role="status" className="px-4 pb-2 text-sm text-muted-foreground" data-testid="courses-cap">
                        {isAr
                          ? `تظهر أحدث ${courses.length} دورة من ${coursesData.count}. استخدم لوحة إدارة Django للبقية.`
                          : `Showing the newest ${courses.length} of ${coursesData.count} courses. Use the Django admin for the rest.`}
                      </p>
                    )}
                    <table className="w-full">
                      <thead>
                        <tr className="border-b border-gray-200 dark:border-gray-700">
                          <th className="text-start py-3 px-4 font-semibold text-gray-700 dark:text-gray-300">
                            {isAr ? 'العنوان' : 'Title'}
                          </th>
                          <th className="text-start py-3 px-4 font-semibold text-gray-700 dark:text-gray-300">
                            {isAr ? 'الحالة' : 'Status'}
                          </th>
                          <th className="text-start py-3 px-4 font-semibold text-gray-700 dark:text-gray-300">
                            {isAr ? 'المستوى' : 'Difficulty'}
                          </th>
                          <th className="text-center py-3 px-4 font-semibold text-gray-700 dark:text-gray-300">
                            {isAr ? 'البطاقات' : 'Cards'}
                          </th>
                          <th className="text-start py-3 px-4 font-semibold text-gray-700 dark:text-gray-300">
                            {isAr ? 'طريقة التعلّم' : 'Learning mode'}
                          </th>
                          <th className="text-start py-3 px-4 font-semibold text-gray-700 dark:text-gray-300">
                            {isAr ? 'تاريخ الإنشاء' : 'Created'}
                          </th>
                          <th className="text-center py-3 px-4 font-semibold text-gray-700 dark:text-gray-300">
                            {isAr ? 'إجراءات' : 'Actions'}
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
                                {course.title}
                              </span>
                              {course.category && (
                                <span className="block text-xs text-gray-500 mt-0.5">
                                  {course.category}
                                </span>
                              )}
                            </td>
                            <td className="py-3 px-4">
                              <Badge
                                variant="outline"
                                className={STATUS_COLORS[course.status === 'archived' ? 'archived' : course.is_published ? 'published' : 'draft']}
                              >
                                {course.status === 'archived'
                                  ? (isAr ? 'مؤرشفة' : 'Archived')
                                  : course.is_published
                                    ? (isAr ? 'منشور' : 'Published')
                                    : (isAr ? 'مسودة' : 'Draft')}
                              </Badge>
                            </td>
                            <td className="py-3 px-4">
                              <Badge
                                variant="outline"
                                className={DIFFICULTY_COLORS[course.difficulty] || ''}
                              >
                                {isAr
                                  ? DIFFICULTY_OPTIONS.find(d => d.value === course.difficulty)?.label_ar || course.difficulty
                                  : course.difficulty}
                              </Badge>
                            </td>
                            <td className="py-3 px-4 text-center text-gray-700 dark:text-gray-300">
                              {course.total_cards}
                            </td>
                            <td className="py-3 px-4">
                              <select
                                aria-label={(isAr ? 'طريقة التعلّم: ' : 'Learning mode: ') + course.title}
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
                                <option value="browse">{isAr ? 'حر (كل البطاقات مفتوحة)' : 'Browse (all cards open)'}</option>
                                <option value="guided">{isAr ? 'موجّه (بالترتيب)' : 'Guided (in order)'}</option>
                              </select>
                            </td>
                            <td className="py-3 px-4 text-sm text-gray-500">
                              {new Date(course.created_at).toLocaleDateString(
                                isAr ? 'ar-SA' : 'en-US',
                                { year: 'numeric', month: 'short', day: 'numeric' }
                              )}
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
                                    ? (isAr ? 'إلغاء النشر' : 'Unpublish')
                                    : (isAr ? 'نشر' : 'Publish')}
                                  aria-label={(course.is_published
                                    ? (isAr ? 'إلغاء النشر: ' : 'Unpublish: ')
                                    : (isAr ? 'نشر: ' : 'Publish: ')) + course.title}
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
                                  title={isAr ? 'تعديل في لوحة الإدارة' : 'Edit in Django Admin'}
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
                  {isAr ? 'توليد دورة بالذكاء الاصطناعي' : 'AI Course Generation'}
                </CardTitle>
              </CardHeader>
              <CardContent>
                <form onSubmit={handleGenerate} className="space-y-6 max-w-2xl">
                  {/* Title */}
                  <div>
                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                      {isAr ? 'عنوان الدورة *' : 'Course Title *'}
                    </label>
                    <input
                      type="text"
                      value={genForm.title}
                      onChange={e => setGenForm(f => ({ ...f, title: e.target.value }))}
                      className="w-full border border-gray-300 dark:border-gray-600 rounded-lg px-4 py-2.5 dark:bg-gray-800 focus:ring-2 focus:ring-teal-500 focus:border-transparent outline-none transition-all"
                      placeholder={isAr ? 'مثال: أساسيات إدارة المشاريع' : 'e.g., Project Management Fundamentals'}
                      required
                      dir={isAr ? 'rtl' : 'ltr'}
                    />
                  </div>

                  {/* Description */}
                  <div>
                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                      {isAr ? 'الوصف' : 'Description'}
                    </label>
                    <textarea
                      value={genForm.description}
                      onChange={e => setGenForm(f => ({ ...f, description: e.target.value }))}
                      className="w-full border border-gray-300 dark:border-gray-600 rounded-lg px-4 py-2.5 dark:bg-gray-800 focus:ring-2 focus:ring-teal-500 focus:border-transparent outline-none transition-all"
                      rows={3}
                      placeholder={isAr ? 'وصف مختصر للدورة المطلوبة...' : 'Brief description of the desired course...'}
                      dir={isAr ? 'rtl' : 'ltr'}
                    />
                  </div>

                  {/* Difficulty & Language */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                        {isAr ? 'المستوى' : 'Difficulty'}
                      </label>
                      <select
                        value={genForm.difficulty}
                        onChange={e => setGenForm(f => ({ ...f, difficulty: e.target.value }))}
                        className="w-full border border-gray-300 dark:border-gray-600 rounded-lg px-4 py-2.5 dark:bg-gray-800 focus:ring-2 focus:ring-teal-500 focus:border-transparent outline-none transition-all"
                      >
                        {DIFFICULTY_OPTIONS.map(opt => (
                          <option key={opt.value} value={opt.value}>
                            {isAr ? opt.label_ar : opt.label}
                          </option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
                        {isAr ? 'اللغة' : 'Language'}
                      </label>
                      <select
                        value={genForm.language}
                        onChange={e => setGenForm(f => ({ ...f, language: e.target.value }))}
                        className="w-full border border-gray-300 dark:border-gray-600 rounded-lg px-4 py-2.5 dark:bg-gray-800 focus:ring-2 focus:ring-teal-500 focus:border-transparent outline-none transition-all"
                      >
                        {LANGUAGE_OPTIONS.map(opt => (
                          <option key={opt.value} value={opt.value}>
                            {isAr ? opt.label_ar : opt.label}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>

                  {/* Target Card Count Slider */}
                  <div>
                    <label className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
                      {isAr ? 'عدد البطاقات المستهدف' : 'Target Card Count'}:
                      <span className="text-teal-600 font-bold ms-2">{genForm.target_card_count}</span>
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
                      <span>30</span>
                      <span>60</span>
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
                        {isAr ? 'جاري التوليد...' : 'Generating...'}
                      </>
                    ) : (
                      <>
                        <Send className="w-4 h-4" />
                        {isAr ? 'بدء التوليد' : 'Start Generation'}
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
                  {isAr ? 'قائمة طلبات التوليد' : 'Generation Requests Queue'}
                </CardTitle>
              </CardHeader>
              <CardContent>
                {requestsLoading ? (
                  <div className="py-12 text-center">
                    <Loader2 className="w-8 h-8 animate-spin mx-auto text-teal-600 mb-2" />
                    <p className="text-gray-500">{isAr ? 'جاري التحميل...' : 'Loading...'}</p>
                  </div>
                ) : requests.length === 0 ? (
                  <EmptyState
                    message={isAr ? 'لا توجد طلبات حالياً' : 'No requests at the moment'}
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
                                {request.title}
                              </h3>
                              <Badge
                                variant="outline"
                                className={STATUS_COLORS[request.status] || ''}
                              >
                                {request.status}
                              </Badge>
                            </div>
                            {request.description && (
                              <p className="text-sm text-gray-600 dark:text-gray-400 mb-2 line-clamp-2">
                                {request.description}
                              </p>
                            )}
                            <div className="flex items-center gap-4 text-xs text-gray-500">
                              {request.requested_by && (
                                <span>{isAr ? 'بواسطة' : 'By'}: {request.requested_by}</span>
                              )}
                              {request.difficulty && (
                                <Badge variant="outline" className={DIFFICULTY_COLORS[request.difficulty] || ''}>
                                  {isAr
                                    ? DIFFICULTY_OPTIONS.find(d => d.value === request.difficulty)?.label_ar || request.difficulty
                                    : request.difficulty}
                                </Badge>
                              )}
                              {request.language && (
                                <span>
                                  {isAr
                                    ? LANGUAGE_OPTIONS.find(l => l.value === request.language)?.label_ar || request.language
                                    : LANGUAGE_OPTIONS.find(l => l.value === request.language)?.label || request.language}
                                </span>
                              )}
                              <span>
                                {new Date(request.created_at).toLocaleDateString(
                                  isAr ? 'ar-SA' : 'en-US',
                                  { year: 'numeric', month: 'short', day: 'numeric' }
                                )}
                              </span>
                            </div>
                          </div>
                          {request.status === 'pending' && (
                            <div className="flex items-center gap-2 shrink-0">
                              <button
                                onClick={() => approveMutation.mutate(request.id)}
                                disabled={approveMutation.isPending}
                                className="inline-flex items-center gap-1 px-3 py-1.5 bg-green-50 text-green-700 rounded-lg hover:bg-green-100 text-sm font-medium transition-colors disabled:opacity-50"
                                title={isAr ? 'موافقة' : 'Approve'}
                              >
                                <CheckCircle className="w-4 h-4" />
                                {isAr ? 'موافقة' : 'Approve'}
                              </button>
                              <button
                                onClick={() => rejectMutation.mutate(request.id)}
                                disabled={rejectMutation.isPending}
                                className="inline-flex items-center gap-1 px-3 py-1.5 bg-red-50 text-red-700 rounded-lg hover:bg-red-100 text-sm font-medium transition-colors disabled:opacity-50"
                                title={isAr ? 'رفض' : 'Reject'}
                              >
                                <XCircle className="w-4 h-4" />
                                {isAr ? 'رفض' : 'Reject'}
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
