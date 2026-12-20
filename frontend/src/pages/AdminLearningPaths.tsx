import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import { toast } from 'sonner';
import { useAuth } from '@/contexts/AuthContext';
import SEO from '@/components/SEO';
import { adminApi } from '@/api/admin';
import { listData } from '@/lib/listData';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { DirIcon } from '@/components/ui/DirIcon';
import { Bdi } from '@/components/ui/Bdi';
import { fmtNumber } from '@/lib/formatAdmin';
import {
  Route as RouteIcon,
  ArrowLeft,
  Loader2,
  ShieldOff,
  Search,
  CheckCircle,
  ToggleLeft,
  BookOpen,
  Clock,
  Users,
} from 'lucide-react';

interface LearningPath {
  id: number;
  user: number;
  user_email: string;
  title: string;
  title_ar: string;
  goal_summary: string;
  estimated_weeks: number;
  total_courses: number;
  total_hours: number;
  is_active: boolean;
  is_accepted: boolean;
  progress_percentage: number;
  path_type: string;
  created_at: string;
}

const PATH_TYPE_COLORS: Record<string, string> = {
  recommended: 'bg-blue-100 text-blue-700 border-blue-200',
  fast_track: 'bg-amber-100 text-amber-700 border-amber-200',
  comprehensive: 'bg-purple-100 text-purple-700 border-purple-200',
};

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
              <p className="text-2xl font-bold text-gray-900 dark:text-white mt-1"><Bdi>{value}</Bdi></p>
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

function EmptyState({ message, icon: Icon }: { message: string; icon: React.ElementType }) {
  return (
    <div className="py-16 text-center">
      <Icon className="w-12 h-12 text-gray-300 dark:text-gray-600 mx-auto mb-4" />
      <p className="text-gray-500 dark:text-gray-400">{message}</p>
    </div>
  );
}

export default function AdminLearningPaths() {
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();
  const { user, isLoading: authLoading } = useAuth();
  const queryClient = useQueryClient();
  const lang = i18n.language;
  const arabic = lang.startsWith('ar');
  const isAdmin = user?.is_staff === true;

  // Static t() calls on purpose, so the key test and the gate can see every key.
  // A value the server adds later shows as it is.
  const pathTypeLabel = (value: string) => {
    if (value === 'recommended') return t('adminLearningPaths.pathTypes.recommended');
    if (value === 'fast_track') return t('adminLearningPaths.pathTypes.fast_track');
    if (value === 'comprehensive') return t('adminLearningPaths.pathTypes.comprehensive');
    return value;
  };

  const [searchQuery, setSearchQuery] = useState('');
  const [activeFilter, setActiveFilter] = useState('all');

  const { data: paths = [], isLoading } = useQuery<LearningPath[]>({
    queryKey: ['admin-learning-paths', searchQuery, activeFilter],
    queryFn: async () => {
      const res = await adminApi.learningPaths.list<unknown>({
        search: searchQuery || undefined,
        is_active: activeFilter !== 'all' ? activeFilter : undefined,
      });
      return listData<LearningPath>(res.data);
    },
    enabled: !!isAdmin,
  });

  const toggleActiveMutation = useMutation({
    mutationFn: async (id: number) => {
      const res = await adminApi.learningPaths.toggleActive(id);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-learning-paths'] });
      toast.success(t('adminLearningPaths.toast.updated'));
    },
    onError: () => {
      toast.error(t('adminLearningPaths.toast.updateFailed'));
    },
  });

  const deleteMutation = useMutation({
    mutationFn: async (id: number) => {
      await adminApi.learningPaths.delete(id);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-learning-paths'] });
      toast.success(t('adminLearningPaths.toast.deleted'));
    },
    onError: () => {
      toast.error(t('adminLearningPaths.toast.deleteFailed'));
    },
  });

  if (authLoading) return <LoadingSkeleton />;
  if (!isAdmin) {
    return (
      <div className="container mx-auto px-4 py-16 text-center">
        <ShieldOff className="w-16 h-16 text-red-400 mx-auto mb-4" />
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
          {t('adminLearningPaths.unauthorized')}
        </h1>
        <p className="text-gray-500">{t('adminLearningPaths.unauthorizedBody')}</p>
      </div>
    );
  }

  const totalPaths = paths.length;
  const activePaths = paths.filter(p => p.is_active).length;
  const acceptedPaths = paths.filter(p => p.is_accepted).length;
  const uniqueUsers = new Set(paths.map(p => p.user)).size;
  const pick = (en: string, ar: string) => (arabic ? ar || en : en);
  const th = 'text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400';

  return (
    <>
      <SEO title={t('adminLearningPaths.seoTitle')} />
      <div className="container mx-auto px-4 py-8">
        <div className="flex items-center gap-4 mb-6">
          <button
            onClick={() => navigate('/admin')}
            aria-label={t('adminLearningPaths.back')}
            className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
          >
            <DirIcon><ArrowLeft className="w-5 h-5" /></DirIcon>
          </button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
              {t('adminLearningPaths.title')}
              <Badge variant="outline" className="ms-2 text-[10px] bg-blue-50 text-blue-700 border-blue-200">
                <Bdi dir="ltr">onboarding.LearningPath</Bdi>
              </Badge>
            </h1>
            <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
              {t('adminLearningPaths.subtitle')}
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          <StatCard
            title={t('adminLearningPaths.stats.total')}
            value={fmtNumber(totalPaths, lang)}
            icon={RouteIcon}
            color="bg-blue-50 text-blue-600 dark:bg-blue-900/30 dark:text-blue-400"
          />
          <StatCard
            title={t('adminLearningPaths.stats.active')}
            value={fmtNumber(activePaths, lang)}
            icon={CheckCircle}
            color="bg-green-50 text-green-600 dark:bg-green-900/30 dark:text-green-400"
          />
          <StatCard
            title={t('adminLearningPaths.stats.accepted')}
            value={fmtNumber(acceptedPaths, lang)}
            icon={BookOpen}
            color="bg-purple-50 text-purple-600 dark:bg-purple-900/30 dark:text-purple-400"
          />
          <StatCard
            title={t('adminLearningPaths.stats.uniqueUsers')}
            value={fmtNumber(uniqueUsers, lang)}
            icon={Users}
            color="bg-amber-50 text-amber-600 dark:bg-amber-900/30 dark:text-amber-400"
          />
        </div>

        <Card>
          <CardHeader>
            <div className="flex flex-col sm:flex-row justify-between gap-4">
              <CardTitle className="text-lg">
                {t('adminLearningPaths.list.title')}
              </CardTitle>
              <div className="flex gap-2 flex-wrap">
                <div className="relative">
                  <Search className="absolute start-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                  <input
                    type="text"
                    dir="auto"
                    placeholder={t('adminLearningPaths.search')}
                    aria-label={t('adminLearningPaths.searchLabel')}
                    value={searchQuery}
                    onChange={e => setSearchQuery(e.target.value)}
                    className="ps-9 pe-3 py-2 border rounded-lg text-sm bg-white dark:bg-gray-800 dark:border-gray-600 w-48"
                  />
                </div>
                <select
                  value={activeFilter}
                  onChange={e => setActiveFilter(e.target.value)}
                  aria-label={t('adminLearningPaths.filterLabel')}
                  className="border rounded-lg px-3 py-2 text-sm bg-white dark:bg-gray-800 dark:border-gray-600"
                >
                  <option value="all">{t('adminLearningPaths.filter.all')}</option>
                  <option value="true">{t('adminLearningPaths.filter.active')}</option>
                  <option value="false">{t('adminLearningPaths.filter.inactive')}</option>
                </select>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <div className="flex justify-center py-12">
                <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
              </div>
            ) : paths.length === 0 ? (
              <EmptyState
                message={t('adminLearningPaths.list.empty')}
                icon={RouteIcon}
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b dark:border-gray-700">
                      <th className={th}>{t('adminLearningPaths.cols.title')}</th>
                      <th className={th}>{t('adminLearningPaths.cols.user')}</th>
                      <th className={th}>{t('adminLearningPaths.cols.type')}</th>
                      <th className={th}>{t('adminLearningPaths.cols.courses')}</th>
                      <th className={th}>{t('adminLearningPaths.cols.hours')}</th>
                      <th className={th}>{t('adminLearningPaths.cols.progress')}</th>
                      <th className={th}>{t('adminLearningPaths.cols.status')}</th>
                      <th className={th}>{t('adminLearningPaths.cols.actions')}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {paths.map(path => (
                      <motion.tr
                        key={path.id}
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        className="border-b dark:border-gray-700/50 hover:bg-gray-50 dark:hover:bg-gray-800/50"
                      >
                        <td className="py-3 px-2 max-w-[200px] truncate font-medium text-gray-900 dark:text-white">
                          <Bdi>{pick(path.title, path.title_ar)}</Bdi>
                        </td>
                        <td className="py-3 px-2 text-xs text-gray-500"><Bdi dir="ltr">{path.user_email}</Bdi></td>
                        <td className="py-3 px-2">
                          <Badge
                            variant="outline"
                            className={PATH_TYPE_COLORS[path.path_type] || 'bg-gray-100 text-gray-700'}
                          >
                            <Bdi>{pathTypeLabel(path.path_type)}</Bdi>
                          </Badge>
                        </td>
                        <td className="py-3 px-2">
                          <span className="inline-flex items-center gap-1">
                            <BookOpen className="w-3 h-3" /> <Bdi>{fmtNumber(path.total_courses, lang)}</Bdi>
                          </span>
                        </td>
                        <td className="py-3 px-2">
                          <span className="inline-flex items-center gap-1">
                            <Clock className="w-3 h-3" /> {t('adminLearningPaths.hours', { count: fmtNumber(path.total_hours, lang) })}
                          </span>
                        </td>
                        <td className="py-3 px-2">
                          <div className="flex items-center gap-2">
                            <div className="w-16 h-1.5 bg-gray-200 dark:bg-gray-700 rounded-full overflow-hidden">
                              <div
                                className="h-full bg-teal-600 rounded-full"
                                style={{ width: `${path.progress_percentage}%` }}
                              />
                            </div>
                            <span className="text-xs text-gray-500">
                              <Bdi dir="ltr">{`${fmtNumber(Math.round(path.progress_percentage), lang)}%`}</Bdi>
                            </span>
                          </div>
                        </td>
                        <td className="py-3 px-2">
                          <div className="flex gap-1">
                            {path.is_active ? (
                              <Badge variant="outline" className="bg-green-50 text-green-700 border-green-200 text-[10px]">
                                {t('adminLearningPaths.status.active')}
                              </Badge>
                            ) : (
                              <Badge variant="outline" className="bg-gray-50 text-gray-500 border-gray-200 text-[10px]">
                                {t('adminLearningPaths.status.inactive')}
                              </Badge>
                            )}
                            {path.is_accepted && (
                              <Badge variant="outline" className="bg-blue-50 text-blue-700 border-blue-200 text-[10px]">
                                {t('adminLearningPaths.status.accepted')}
                              </Badge>
                            )}
                          </div>
                        </td>
                        <td className="py-3 px-2">
                          <div className="flex gap-2">
                            <button
                              onClick={() => toggleActiveMutation.mutate(path.id)}
                              disabled={toggleActiveMutation.isPending}
                              aria-label={path.is_active
                                ? t('adminLearningPaths.deactivateNamed', { name: pick(path.title, path.title_ar) })
                                : t('adminLearningPaths.activateNamed', { name: pick(path.title, path.title_ar) })}
                              className="text-xs font-medium text-blue-600 hover:text-blue-700 disabled:opacity-50 inline-flex items-center gap-1"
                            >
                              <ToggleLeft className="w-3.5 h-3.5" />
                              {path.is_active ? t('adminLearningPaths.deactivate') : t('adminLearningPaths.activate')}
                            </button>
                            <button
                              onClick={() => {
                                if (confirm(t('adminLearningPaths.confirmDelete'))) {
                                  deleteMutation.mutate(path.id);
                                }
                              }}
                              disabled={deleteMutation.isPending}
                              aria-label={t('adminLearningPaths.deleteNamed', { name: pick(path.title, path.title_ar) })}
                              className="text-xs font-medium text-red-600 hover:text-red-700 disabled:opacity-50"
                            >
                              {t('adminLearningPaths.delete')}
                            </button>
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
      </div>
    </>
  );
}
