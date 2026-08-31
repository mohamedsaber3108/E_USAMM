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
  Map,
  Target,
  Layers,
  Flag,
  ArrowLeft,
  Loader2,
  ShieldOff,
  Search,
  CheckCircle,
  XCircle,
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
  const { i18n } = useTranslation();
  const { user, isLoading: authLoading } = useAuth();
  const queryClient = useQueryClient();
  const isAr = i18n.language === 'ar';
  const isAdmin = user?.is_staff === true;

  const [goalSearch, setGoalSearch] = useState('');
  const [selectedRoadmap, setSelectedRoadmap] = useState<number | null>(null);

  // Fetch career goals
  const { data: goals = [], isLoading: goalsLoading } = useQuery<CareerGoal[]>({
    queryKey: ['admin-career-goals', goalSearch],
    queryFn: async () => {
      const params: Record<string, string> = {};
      if (goalSearch) params.search = goalSearch;
      const res = await client.get('/careers/admin/goals/', { params });
      return res.data;
    },
    enabled: !!isAdmin,
  });

  // Fetch roadmaps
  const { data: roadmaps = [], isLoading: roadmapsLoading } = useQuery<RoadmapItem[]>({
    queryKey: ['admin-roadmaps'],
    queryFn: async () => {
      const res = await client.get('/careers/admin/roadmaps/');
      return res.data;
    },
    enabled: !!isAdmin,
  });

  // Fetch stages for selected roadmap
  const { data: stages = [] } = useQuery<RoadmapStage[]>({
    queryKey: ['admin-roadmap-stages', selectedRoadmap],
    queryFn: async () => {
      const res = await client.get('/careers/admin/stages/', { params: { roadmap: selectedRoadmap } });
      return res.data;
    },
    enabled: !!isAdmin && selectedRoadmap !== null,
  });

  // Toggle goal active
  const toggleGoalMutation = useMutation({
    mutationFn: async (slug: string) => {
      const res = await client.post(`/careers/admin/goals/${slug}/toggle-active/`);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-career-goals'] });
      toast.success(isAr ? 'تم تحديث الحالة' : 'Status updated');
    },
    onError: () => {
      toast.error(isAr ? 'فشل التحديث' : 'Update failed');
    },
  });

  if (authLoading) return <LoadingSkeleton />;
  if (!isAdmin) {
    return (
      <div className="container mx-auto px-4 py-16 text-center">
        <ShieldOff className="w-16 h-16 text-red-400 mx-auto mb-4" />
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
          {isAr ? 'غير مصرح' : 'Unauthorized'}
        </h1>
        <p className="text-gray-500">{isAr ? 'هذه الصفحة للمشرفين فقط' : 'This page is for administrators only'}</p>
      </div>
    );
  }

  const totalGoals = goals.length;
  const activeGoals = goals.filter(g => g.active).length;
  const totalRoadmaps = roadmaps.length;
  const totalHours = roadmaps.reduce((sum, r) => sum + r.total_estimated_hours, 0);

  return (
    <>
      <SEO title={isAr ? 'إدارة خرائط الطريق المهنية' : 'Career Roadmap Management'} />
      <div className="container mx-auto px-4 py-8">
        <div className="flex items-center gap-4 mb-6">
          <button
            onClick={() => navigate('/admin')}
            className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
              {isAr ? 'خرائط الطريق المهنية' : 'Career Roadmaps'}
              <Badge variant="outline" className="ms-2 text-[10px] bg-purple-50 text-purple-700 border-purple-200">
                careers.Roadmap
              </Badge>
            </h1>
            <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
              {isAr ? 'الأهداف المهنية وخرائط الطريق والمراحل' : 'Career goals, roadmaps, stages, and milestones'}
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          <StatCard
            title={isAr ? 'الأهداف المهنية' : 'Career Goals'}
            value={totalGoals}
            icon={Target}
            color="bg-blue-50 text-blue-600 dark:bg-blue-900/30 dark:text-blue-400"
          />
          <StatCard
            title={isAr ? 'أهداف نشطة' : 'Active Goals'}
            value={activeGoals}
            icon={CheckCircle}
            color="bg-green-50 text-green-600 dark:bg-green-900/30 dark:text-green-400"
          />
          <StatCard
            title={isAr ? 'خرائط الطريق' : 'Roadmaps'}
            value={totalRoadmaps}
            icon={Map}
            color="bg-purple-50 text-purple-600 dark:bg-purple-900/30 dark:text-purple-400"
          />
          <StatCard
            title={isAr ? 'إجمالي الساعات' : 'Total Hours'}
            value={totalHours}
            icon={Clock}
            color="bg-amber-50 text-amber-600 dark:bg-amber-900/30 dark:text-amber-400"
          />
        </div>

        <Tabs defaultValue="goals" className="space-y-6">
          <TabsList>
            <TabsTrigger value="goals">
              <Target className="w-4 h-4 me-2" />
              {isAr ? 'الأهداف' : 'Career Goals'}
            </TabsTrigger>
            <TabsTrigger value="roadmaps">
              <Map className="w-4 h-4 me-2" />
              {isAr ? 'خرائط الطريق' : 'Roadmaps'}
            </TabsTrigger>
          </TabsList>

          {/* === Goals Tab === */}
          <TabsContent value="goals">
            <Card>
              <CardHeader>
                <div className="flex flex-col sm:flex-row justify-between gap-4">
                  <CardTitle className="text-lg">{isAr ? 'الأهداف المهنية' : 'Career Goals'}</CardTitle>
                  <div className="relative">
                    <Search className="absolute start-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                    <input
                      type="text"
                      placeholder={isAr ? 'بحث...' : 'Search...'}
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
                  <EmptyState message={isAr ? 'لا توجد أهداف' : 'No career goals found'} icon={Target} />
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b dark:border-gray-700">
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {isAr ? 'العنوان' : 'Title'}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {isAr ? 'المستوى' : 'Level'}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {isAr ? 'المدة' : 'Timeline'}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {isAr ? 'المستخدمون' : 'Users'}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {isAr ? 'الحالة' : 'Status'}
                          </th>
                          <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                            {isAr ? 'الإجراءات' : 'Actions'}
                          </th>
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
                                  {isAr ? (goal.title_ar || goal.title) : goal.title}
                                </span>
                              </div>
                            </td>
                            <td className="py-3 px-2">
                              <Badge
                                variant="outline"
                                className={DIFFICULTY_COLORS[goal.difficulty_level] || 'bg-gray-100 text-gray-700'}
                              >
                                {goal.difficulty_level}
                              </Badge>
                            </td>
                            <td className="py-3 px-2 text-gray-500">
                              {goal.avg_timeline_months} {isAr ? 'شهر' : 'months'}
                            </td>
                            <td className="py-3 px-2 text-gray-500">{goal.user_count}</td>
                            <td className="py-3 px-2">
                              {goal.active ? (
                                <Badge variant="outline" className="bg-green-50 text-green-700 border-green-200 text-[10px]">
                                  {isAr ? 'نشط' : 'Active'}
                                </Badge>
                              ) : (
                                <Badge variant="outline" className="bg-gray-50 text-gray-500 border-gray-200 text-[10px]">
                                  {isAr ? 'معطل' : 'Inactive'}
                                </Badge>
                              )}
                            </td>
                            <td className="py-3 px-2">
                              <button
                                onClick={() => toggleGoalMutation.mutate(goal.slug)}
                                disabled={toggleGoalMutation.isPending}
                                className="text-xs font-medium text-blue-600 hover:text-blue-700 disabled:opacity-50 inline-flex items-center gap-1"
                              >
                                <ToggleLeft className="w-3.5 h-3.5" />
                                {goal.active ? (isAr ? 'تعطيل' : 'Deactivate') : (isAr ? 'تفعيل' : 'Activate')}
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
                <CardTitle className="text-lg">{isAr ? 'خرائط الطريق' : 'Roadmaps & Stages'}</CardTitle>
              </CardHeader>
              <CardContent>
                {roadmapsLoading ? (
                  <div className="flex justify-center py-12">
                    <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
                  </div>
                ) : roadmaps.length === 0 ? (
                  <EmptyState message={isAr ? 'لا توجد خرائط' : 'No roadmaps found'} icon={Map} />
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
                                  {isAr ? (roadmap.title_ar || roadmap.title) : roadmap.title}
                                </h3>
                                <p className="text-xs text-gray-500 mt-1">
                                  {isAr ? 'الهدف:' : 'Goal:'} {roadmap.career_goal_title}
                                </p>
                              </div>
                              <div className="flex gap-2 text-xs text-gray-500">
                                <span className="inline-flex items-center gap-1">
                                  <Layers className="w-3 h-3" /> {roadmap.stage_count} {isAr ? 'مراحل' : 'stages'}
                                </span>
                                <span className="inline-flex items-center gap-1">
                                  <Clock className="w-3 h-3" /> {roadmap.total_estimated_hours}h
                                </span>
                              </div>
                            </div>

                            {/* Expand stages */}
                            <button
                              onClick={() => setSelectedRoadmap(selectedRoadmap === roadmap.id ? null : roadmap.id)}
                              className="mt-2 text-xs text-teal-600 hover:text-teal-700 font-medium"
                            >
                              {selectedRoadmap === roadmap.id
                                ? (isAr ? 'إخفاء المراحل' : 'Hide stages')
                                : (isAr ? 'عرض المراحل' : 'Show stages')}
                            </button>

                            {selectedRoadmap === roadmap.id && stages.length > 0 && (
                              <div className="mt-3 border-t pt-3 space-y-2">
                                {stages.map(stage => (
                                  <div
                                    key={stage.id}
                                    className="flex items-center gap-3 p-2 rounded-lg bg-gray-50 dark:bg-gray-800/50"
                                  >
                                    <span className="w-6 h-6 rounded-full bg-teal-100 text-teal-700 text-xs font-bold flex items-center justify-center">
                                      {stage.position}
                                    </span>
                                    <div className="flex-1">
                                      <p className="text-sm font-medium text-gray-900 dark:text-white">
                                        {isAr ? (stage.title_ar || stage.title) : stage.title}
                                      </p>
                                      <p className="text-[10px] text-gray-500">
                                        {stage.milestone_count} {isAr ? 'معالم' : 'milestones'} · {stage.estimated_weeks} {isAr ? 'أسابيع' : 'weeks'}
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
