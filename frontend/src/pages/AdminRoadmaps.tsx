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
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { DirIcon } from '@/components/ui/DirIcon';
import { Bdi } from '@/components/ui/Bdi';
import { fmtNumber } from '@/lib/formatAdmin';
import {
  Map,
  Target,
  Layers,
  Flag,
  ArrowLeft,
  Loader2,
  ShieldOff,
  Search,
  CheckCircle,
  Clock,
  ToggleLeft,
} from 'lucide-react';

interface CareerGoal {
  id: number;
  title: string;
  title_ar: string;
  slug: string;
  description: string;
  icon: string;
  color_hex: string;
  difficulty_level: string;
  avg_timeline_months: number;
  user_count: number;
  active: boolean;
  created_at: string;
}

interface RoadmapItem {
  id: number;
  career_goal: number;
  career_goal_title: string;
  title: string;
  title_ar: string;
  description: string;
  total_estimated_hours: number;
  stage_count: number;
  created_at: string;
}

interface RoadmapStage {
  id: number;
  roadmap: number;
  title: string;
  title_ar: string;
  position: number;
  estimated_weeks: number;
  milestone_count: number;
}

const DIFFICULTY_COLORS: Record<string, string> = {
  beginner: 'bg-green-100 text-green-700 border-green-200',
  intermediate: 'bg-amber-100 text-amber-700 border-amber-200',
  advanced: 'bg-red-100 text-red-700 border-red-200',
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

export default function AdminRoadmaps() {
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();
  const { user, isLoading: authLoading } = useAuth();
  const queryClient = useQueryClient();
  const lang = i18n.language;
  const arabic = lang.startsWith('ar');
  const isAdmin = user?.is_staff === true;

  // Static t() calls on purpose, so the key test and the gate can see every key.
  // A value the server adds later shows as it is.
  const difficultyLabel = (value: string) => {
    if (value === 'beginner') return t('adminRoadmaps.difficulty.beginner');
    if (value === 'intermediate') return t('adminRoadmaps.difficulty.intermediate');
    if (value === 'advanced') return t('adminRoadmaps.difficulty.advanced');
    return value;
  };

  const [goalSearch, setGoalSearch] = useState('');
  const [selectedRoadmap, setSelectedRoadmap] = useState<number | null>(null);

  // Fetch career goals
  const { data: goals = [], isLoading: goalsLoading } = useQuery<CareerGoal[]>({
    queryKey: ['admin-career-goals', goalSearch],
    queryFn: async () => {
      const res = await adminApi.careers.goals<unknown>({ search: goalSearch || undefined });
      return listData<CareerGoal>(res.data);
    },
    enabled: !!isAdmin,
  });

  // Fetch roadmaps
  const { data: roadmaps = [], isLoading: roadmapsLoading } = useQuery<RoadmapItem[]>({
    queryKey: ['admin-roadmaps'],
    queryFn: async () => {
      const res = await adminApi.careers.roadmaps<unknown>();
      return listData<RoadmapItem>(res.data);
    },
    enabled: !!isAdmin,
  });

  // Fetch stages for selected roadmap
  const { data: stages = [] } = useQuery<RoadmapStage[]>({
    queryKey: ['admin-roadmap-stages', selectedRoadmap],
    queryFn: async () => {
      const res = await adminApi.careers.stages<unknown>(selectedRoadmap!);
      return listData<RoadmapStage>(res.data);
    },
    enabled: !!isAdmin && selectedRoadmap !== null,
  });

  // Toggle goal active
  const toggleGoalMutation = useMutation({
    mutationFn: async (slug: string) => {
      const res = await adminApi.careers.toggleGoalActive(slug);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-career-goals'] });
      toast.success(t('adminRoadmaps.toast.updated'));
    },
    onError: () => {
      toast.error(t('adminRoadmaps.toast.updateFailed'));
    },
  });

  if (authLoading) return <LoadingSkeleton />;
  if (!isAdmin) {
    return (
      <div className="container mx-auto px-4 py-16 text-center">
        <ShieldOff className="w-16 h-16 text-red-400 mx-auto mb-4" />
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
          {t('adminRoadmaps.unauthorized')}
        </h1>
        <p className="text-gray-500">{t('adminRoadmaps.unauthorizedBody')}</p>
      </div>
    );
  }

  const totalGoals = goals.length;
  const activeGoals = goals.filter(g => g.active).length;
  const totalRoadmaps = roadmaps.length;
  const totalHours = roadmaps.reduce((sum, r) => sum + r.total_estimated_hours, 0);
  const pick = (en: string, ar: string) => (arabic ? ar || en : en);
  const th = 'text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400';

  return (
    <>
      <SEO title={t('adminRoadmaps.seoTitle')} />
      <div className="container mx-auto px-4 py-8">
        <div className="flex items-center gap-4 mb-6">
          <button
            onClick={() => navigate('/admin')}
            aria-label={t('adminRoadmaps.back')}
            className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
          >
            <DirIcon><ArrowLeft className="w-5 h-5" /></DirIcon>
          </button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
              {t('adminRoadmaps.title')}
              <Badge variant="outline" className="ms-2 text-[10px] bg-purple-50 text-purple-700 border-purple-200">
                <Bdi dir="ltr">careers.Roadmap</Bdi>
              </Badge>
            </h1>
            <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
              {t('adminRoadmaps.subtitle')}
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          <StatCard
            title={t('adminRoadmaps.stats.goals')}
            value={fmtNumber(totalGoals, lang)}
            icon={Target}
            color="bg-blue-50 text-blue-600 dark:bg-blue-900/30 dark:text-blue-400"
          />
          <StatCard
            title={t('adminRoadmaps.stats.activeGoals')}
            value={fmtNumber(activeGoals, lang)}
            icon={CheckCircle}
            color="bg-green-50 text-green-600 dark:bg-green-900/30 dark:text-green-400"
          />
          <StatCard
            title={t('adminRoadmaps.stats.roadmaps')}
            value={fmtNumber(totalRoadmaps, lang)}
            icon={Map}
            color="bg-purple-50 text-purple-600 dark:bg-purple-900/30 dark:text-purple-400"
          />
          <StatCard
            title={t('adminRoadmaps.stats.totalHours')}
            value={fmtNumber(totalHours, lang)}
            icon={Clock}
            color="bg-amber-50 text-amber-600 dark:bg-amber-900/30 dark:text-amber-400"
          />
        </div>

        <Tabs defaultValue="goals" className="space-y-6">
          <TabsList>
            <TabsTrigger value="goals">
              <Target className="w-4 h-4 me-2" />
              {t('adminRoadmaps.tabs.goals')}
            </TabsTrigger>
            <TabsTrigger value="roadmaps">
              <Map className="w-4 h-4 me-2" />
              {t('adminRoadmaps.tabs.roadmaps')}
            </TabsTrigger>
          </TabsList>

          {/* === Goals Tab === */}
          <TabsContent value="goals">
            <Card>
              <CardHeader>
                <div className="flex flex-col sm:flex-row justify-between gap-4">
                  <CardTitle className="text-lg">{t('adminRoadmaps.goals.title')}</CardTitle>
                  <div className="relative">
                    <Search className="absolute start-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                    <input
                      type="text"
                      dir="auto"
                      placeholder={t('adminRoadmaps.search')}
                      aria-label={t('adminRoadmaps.searchLabel')}
                      value={goalSearch}
                      onChange={e => setGoalSearch(e.target.value)}
                      className="ps-9 pe-3 py-2 border rounded-lg text-sm bg-white dark:bg-gray-800 dark:border-gray-600 w-48"
                    />
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                {goalsLoading ? (
                  <div className="flex justify-center py-12">
                    <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
                  </div>
                ) : goals.length === 0 ? (
                  <EmptyState message={t('adminRoadmaps.goals.empty')} icon={Target} />
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b dark:border-gray-700">
                          <th className={th}>{t('adminRoadmaps.cols.title')}</th>
                          <th className={th}>{t('adminRoadmaps.cols.level')}</th>
                          <th className={th}>{t('adminRoadmaps.cols.timeline')}</th>
                          <th className={th}>{t('adminRoadmaps.cols.users')}</th>
                          <th className={th}>{t('adminRoadmaps.cols.status')}</th>
                          <th className={th}>{t('adminRoadmaps.cols.actions')}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {goals.map(goal => (
                          <motion.tr
                            key={goal.id}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            className="border-b dark:border-gray-700/50 hover:bg-gray-50 dark:hover:bg-gray-800/50"
                          >
                            <td className="py-3 px-2">
                              <div className="flex items-center gap-2">
                                <div
                                  className="w-3 h-3 rounded-full"
                                  style={{ backgroundColor: goal.color_hex }}
                                />
                                <span className="font-medium text-gray-900 dark:text-white">
                                  <Bdi>{pick(goal.title, goal.title_ar)}</Bdi>
                                </span>
                              </div>
                            </td>
                            <td className="py-3 px-2">
                              <Badge
                                variant="outline"
                                className={DIFFICULTY_COLORS[goal.difficulty_level] || 'bg-gray-100 text-gray-700'}
                              >
                                <Bdi>{difficultyLabel(goal.difficulty_level)}</Bdi>
                              </Badge>
                            </td>
                            <td className="py-3 px-2 text-gray-500">
                              {t('adminRoadmaps.months', { count: fmtNumber(goal.avg_timeline_months, lang) })}
                            </td>
                            <td className="py-3 px-2 text-gray-500"><Bdi>{fmtNumber(goal.user_count, lang)}</Bdi></td>
                            <td className="py-3 px-2">
                              {goal.active ? (
                                <Badge variant="outline" className="bg-green-50 text-green-700 border-green-200 text-[10px]">
                                  {t('adminRoadmaps.status.active')}
                                </Badge>
                              ) : (
                                <Badge variant="outline" className="bg-gray-50 text-gray-500 border-gray-200 text-[10px]">
                                  {t('adminRoadmaps.status.inactive')}
                                </Badge>
                              )}
                            </td>
                            <td className="py-3 px-2">
                              <button
                                onClick={() => toggleGoalMutation.mutate(goal.slug)}
                                disabled={toggleGoalMutation.isPending}
                                aria-label={goal.active
                                  ? t('adminRoadmaps.deactivateNamed', { name: pick(goal.title, goal.title_ar) })
                                  : t('adminRoadmaps.activateNamed', { name: pick(goal.title, goal.title_ar) })}
                                className="text-xs font-medium text-blue-600 hover:text-blue-700 disabled:opacity-50 inline-flex items-center gap-1"
                              >
                                <ToggleLeft className="w-3.5 h-3.5" />
                                {goal.active ? t('adminRoadmaps.deactivate') : t('adminRoadmaps.activate')}
                              </button>
                            </td>
                          </motion.tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          {/* === Roadmaps Tab === */}
          <TabsContent value="roadmaps">
            <Card>
              <CardHeader>
                <CardTitle className="text-lg">{t('adminRoadmaps.roadmaps.title')}</CardTitle>
              </CardHeader>
              <CardContent>
                {roadmapsLoading ? (
                  <div className="flex justify-center py-12">
                    <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
                  </div>
                ) : roadmaps.length === 0 ? (
                  <EmptyState message={t('adminRoadmaps.roadmaps.empty')} icon={Map} />
                ) : (
                  <div className="space-y-4">
                    {roadmaps.map(roadmap => (
                      <motion.div
                        key={roadmap.id}
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                      >
                        <Card className="border">
                          <CardContent className="pt-4 pb-4">
                            <div className="flex items-start justify-between">
                              <div>
                                <h3 className="font-semibold text-gray-900 dark:text-white">
                                  <Bdi>{pick(roadmap.title, roadmap.title_ar)}</Bdi>
                                </h3>
                                <p className="text-xs text-gray-500 mt-1">
                                  {t('adminRoadmaps.goalLabel')} <Bdi>{roadmap.career_goal_title}</Bdi>
                                </p>
                              </div>
                              <div className="flex gap-2 text-xs text-gray-500">
                                <span className="inline-flex items-center gap-1">
                                  <Layers className="w-3 h-3" /> {t('adminRoadmaps.stages', { count: fmtNumber(roadmap.stage_count, lang) })}
                                </span>
                                <span className="inline-flex items-center gap-1">
                                  <Clock className="w-3 h-3" /> {t('adminRoadmaps.hours', { count: fmtNumber(roadmap.total_estimated_hours, lang) })}
                                </span>
                              </div>
                            </div>

                            {/* Expand stages */}
                            <button
                              onClick={() => setSelectedRoadmap(selectedRoadmap === roadmap.id ? null : roadmap.id)}
                              aria-expanded={selectedRoadmap === roadmap.id}
                              className="mt-2 text-xs text-teal-600 hover:text-teal-700 font-medium"
                            >
                              {selectedRoadmap === roadmap.id
                                ? t('adminRoadmaps.hideStages')
                                : t('adminRoadmaps.showStages')}
                            </button>

                            {selectedRoadmap === roadmap.id && stages.length > 0 && (
                              <div className="mt-3 border-t pt-3 space-y-2">
                                {stages.map(stage => (
                                  <div
                                    key={stage.id}
                                    className="flex items-center gap-3 p-2 rounded-lg bg-gray-50 dark:bg-gray-800/50"
                                  >
                                    <span className="w-6 h-6 rounded-full bg-teal-100 text-teal-700 text-xs font-bold flex items-center justify-center">
                                      <Bdi>{fmtNumber(stage.position, lang)}</Bdi>
                                    </span>
                                    <div className="flex-1">
                                      <p className="text-sm font-medium text-gray-900 dark:text-white">
                                        <Bdi>{pick(stage.title, stage.title_ar)}</Bdi>
                                      </p>
                                      <p className="text-[10px] text-gray-500">
                                        {t('adminRoadmaps.stageMeta', {
                                          milestones: fmtNumber(stage.milestone_count, lang),
                                          weeks: fmtNumber(stage.estimated_weeks, lang),
                                        })}
                                      </p>
                                    </div>
                                    <Flag className="w-3.5 h-3.5 text-gray-400" />
                                  </div>
                                ))}
                              </div>
                            )}
                          </CardContent>
                        </Card>
                      </motion.div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </>
  );
}
