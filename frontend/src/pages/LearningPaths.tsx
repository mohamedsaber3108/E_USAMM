import { useState, useMemo } from 'react';
import QueryErrorState from '@/components/QueryErrorState';
import { useQuery } from '@tanstack/react-query';
import { useSearchParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion, AnimatePresence, type Variants } from 'framer-motion';
import { useAuth } from '@/contexts/AuthContext';
import SEO from '@/components/SEO';
import client from '@/api/client';
import { Badge } from '@/components/ui/badge';
import { Progress } from '@/components/ui/progress';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from '@/components/ui/dialog';
import { SkeletonGrid } from '@/components/LoadingSkeletons';
import { Skeleton } from '@/components/LoadingSpinner';
import {
  BookOpen,
  Clock,
  Layers,
  GraduationCap,
  ChevronRight,
  Target,
  Rocket,
  CheckCircle2,
  Play,
} from 'lucide-react';

// Types
interface LearningPathCourse {
  id: number;
  title: string;
  slug: string;
}

interface LearningPathPhase {
  title: string;
  courses: LearningPathCourse[];
}

interface LearningPath {
  id: number;
  title: string;
  title_ar: string;
  description: string;
  description_ar: string;
  domain: string;
  difficulty: 'beginner' | 'intermediate' | 'advanced';
  estimated_duration_weeks: number;
  phases: LearningPathPhase[];
  total_courses: number;
  is_active: boolean;
}

interface MyPath extends LearningPath {
  progress_percentage: number;
  current_phase: number;
  completed_courses: number;
}

// Difficulty styling
const difficultyConfig: Record<string, { color: string; label: string; labelAr: string }> = {
  beginner: { color: 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300 border-green-200 dark:border-green-800', label: 'Beginner', labelAr: 'مبتدئ' },
  intermediate: { color: 'bg-blue-100 text-blue-800 dark:bg-blue-900/30 dark:text-blue-300 border-blue-200 dark:border-blue-800', label: 'Intermediate', labelAr: 'متوسط' },
  advanced: { color: 'bg-purple-100 text-purple-800 dark:bg-purple-900/30 dark:text-purple-300 border-purple-200 dark:border-purple-800', label: 'Advanced', labelAr: 'متقدم' },
};

// Domain colors for badges
const domainColors: Record<string, string> = {
  technology: 'bg-indigo-100 text-indigo-800 dark:bg-indigo-900/30 dark:text-indigo-300',
  business: 'bg-amber-100 text-amber-800 dark:bg-amber-900/30 dark:text-amber-300',
  marketing: 'bg-rose-100 text-rose-800 dark:bg-rose-900/30 dark:text-rose-300',
  design: 'bg-pink-100 text-pink-800 dark:bg-pink-900/30 dark:text-pink-300',
  'data-science': 'bg-cyan-100 text-cyan-800 dark:bg-cyan-900/30 dark:text-cyan-300',
  finance: 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/30 dark:text-emerald-300',
  healthcare: 'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-300',
  education: 'bg-teal-100 text-teal-800 dark:bg-teal-900/30 dark:text-teal-300',
  engineering: 'bg-slate-100 text-slate-800 dark:bg-slate-900/30 dark:text-slate-300',
  default: 'bg-gray-100 text-gray-800 dark:bg-gray-900/30 dark:text-gray-300',
};

// Animation variants
const container = {
  hidden: {},
  show: { transition: { staggerChildren: 0.08 } },
};

const item: Variants = {
  hidden: { opacity: 0, y: 20 },
  show: { opacity: 1, y: 0, transition: { duration: 0.4, ease: [0.22, 1, 0.36, 1] } },
};

// Skeleton for path cards
function PathCardSkeleton() {
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="bg-white dark:bg-gray-800 rounded-2xl p-6 border border-gray-200 dark:border-gray-700 space-y-4"
    >
      <div className="flex gap-2">
        <Skeleton className="w-20 h-5 rounded-full" />
        <Skeleton className="w-24 h-5 rounded-full" />
      </div>
      <Skeleton className="w-3/4 h-6" />
      <Skeleton className="w-full h-4" />
      <Skeleton className="w-5/6 h-4" />
      <div className="flex gap-4 pt-2">
        <Skeleton className="w-20 h-4" />
        <Skeleton className="w-20 h-4" />
        <Skeleton className="w-20 h-4" />
      </div>
      <Skeleton className="w-full h-10 rounded-lg" />
    </motion.div>
  );
}

// Path Card Component
function PathCard({
  path,
  isCurrentPath,
  myPath,
  onSelect,
  isAr,
}: {
  path: LearningPath;
  isCurrentPath: boolean;
  myPath?: MyPath | null;
  onSelect: (path: LearningPath) => void;
  isAr: boolean;
}) {
  const title = isAr ? path.title_ar || path.title : path.title;
  const description = isAr ? path.description_ar || path.description : path.description;
  const diffConfig = difficultyConfig[path.difficulty] || difficultyConfig.beginner;
  const domainColor = domainColors[path.domain] || domainColors.default;

  return (
    <motion.div
      variants={item}
      whileHover={{ y: -4 }}
      transition={{ duration: 0.3, ease: [0.22, 1, 0.36, 1] }}
    >
      <button
        onClick={() => onSelect(path)}
        className="w-full text-start group block focus:outline-none focus:ring-2 focus:ring-teal-500 focus:ring-offset-2 rounded-2xl"
        dir={isAr ? 'rtl' : 'ltr'}
      >
        <div className={`bg-white dark:bg-gray-800 rounded-2xl border overflow-hidden shadow-sm hover:shadow-xl transition-all duration-300 h-full ${
          isCurrentPath
            ? 'border-teal-300 dark:border-teal-700 ring-2 ring-teal-100 dark:ring-teal-900/30'
            : 'border-gray-200 dark:border-gray-700'
        }`}>
          {/* Top accent bar */}
          <div className="h-1.5 bg-gradient-to-r from-teal-500 to-cyan-500" />

          <div className="p-6">
            {/* Badges row */}
            <div className="flex flex-wrap gap-2 mb-4">
              <span className={`text-[10px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-full ${domainColor}`}>
                {path.domain}
              </span>
              <span className={`text-[10px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-full border ${diffConfig.color}`}>
                {isAr ? diffConfig.labelAr : diffConfig.label}
              </span>
              {isCurrentPath && (
                <span className="text-[10px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-full bg-teal-100 text-teal-800 dark:bg-teal-900/30 dark:text-teal-300">
                  {isAr ? 'مسارك الحالي' : 'Current'}
                </span>
              )}
            </div>

            {/* Title */}
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2 group-hover:text-teal-700 dark:group-hover:text-teal-400 transition-colors line-clamp-2">
              {title}
            </h3>

            {/* Description */}
            <p className="text-sm text-gray-600 dark:text-gray-400 line-clamp-2 mb-4">
              {description}
            </p>

            {/* Metadata */}
            <div className="flex flex-wrap gap-4 text-xs text-gray-500 dark:text-gray-400 mb-4">
              <span className="flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5" />
                {path.estimated_duration_weeks} {isAr ? 'أسابيع' : 'weeks'}
              </span>
              <span className="flex items-center gap-1.5">
                <BookOpen className="w-3.5 h-3.5" />
                {path.total_courses} {isAr ? 'دورة' : 'courses'}
              </span>
              <span className="flex items-center gap-1.5">
                <Layers className="w-3.5 h-3.5" />
                {path.phases.length} {isAr ? 'مراحل' : 'phases'}
              </span>
            </div>

            {/* Progress if current path */}
            {isCurrentPath && myPath && (
              <div className="mb-4">
                <div className="flex justify-between text-xs font-medium text-gray-600 dark:text-gray-400 mb-1.5">
                  <span>{isAr ? 'التقدم' : 'Progress'}</span>
                  <span>{Math.round(myPath.progress_percentage)}%</span>
                </div>
                <Progress value={myPath.progress_percentage} className="h-2" />
                <p className="text-[10px] text-gray-500 dark:text-gray-500 mt-1.5">
                  {myPath.completed_courses}/{myPath.total_courses} {isAr ? 'دورات مكتملة' : 'courses completed'}
                </p>
              </div>
            )}

            {/* CTA */}
            <div className="pt-4 border-t border-gray-100 dark:border-gray-700">
              <span className="inline-flex items-center gap-2 text-sm font-semibold text-teal-700 dark:text-teal-400 group-hover:gap-3 transition-all">
                {isCurrentPath
                  ? (isAr ? 'متابعة' : 'Continue')
                  : (isAr ? 'استعراض المسار' : 'View Path')
                }
                <ChevronRight className="w-4 h-4 rtl:rotate-180" />
              </span>
            </div>
          </div>
        </div>
      </button>
    </motion.div>
  );
}

// Path Detail Modal
function PathDetailModal({
  path,
  isCurrentPath,
  myPath,
  open,
  onClose,
  isAr,
}: {
  path: LearningPath | null;
  isCurrentPath: boolean;
  myPath?: MyPath | null;
  open: boolean;
  onClose: () => void;
  isAr: boolean;
}) {
  if (!path) return null;

  const title = isAr ? path.title_ar || path.title : path.title;
  const description = isAr ? path.description_ar || path.description : path.description;
  const diffConfig = difficultyConfig[path.difficulty] || difficultyConfig.beginner;
  const domainColor = domainColors[path.domain] || domainColors.default;

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="max-w-2xl max-h-[85vh] overflow-y-auto" dir={isAr ? 'rtl' : 'ltr'}>
        <DialogHeader>
          <div className="flex flex-wrap gap-2 mb-2">
            <span className={`text-[10px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-full ${domainColor}`}>
              {path.domain}
            </span>
            <span className={`text-[10px] font-bold uppercase tracking-wider px-2.5 py-1 rounded-full border ${diffConfig.color}`}>
              {isAr ? diffConfig.labelAr : diffConfig.label}
            </span>
          </div>
          <DialogTitle className="text-xl font-bold text-gray-900 dark:text-white">
            {title}
          </DialogTitle>
          <DialogDescription className="text-sm text-gray-600 dark:text-gray-400 mt-1">
            {description}
          </DialogDescription>
        </DialogHeader>

        {/* Stats row */}
        <div className="grid grid-cols-3 gap-4 py-4 border-y border-gray-100 dark:border-gray-700">
          <div className="text-center">
            <div className="flex items-center justify-center w-10 h-10 mx-auto rounded-full bg-teal-50 dark:bg-teal-900/20 mb-2">
              <Clock className="w-5 h-5 text-teal-600 dark:text-teal-400" />
            </div>
            <p className="text-lg font-bold text-gray-900 dark:text-white">{path.estimated_duration_weeks}</p>
            <p className="text-xs text-gray-500 dark:text-gray-400">{isAr ? 'أسابيع' : 'Weeks'}</p>
          </div>
          <div className="text-center">
            <div className="flex items-center justify-center w-10 h-10 mx-auto rounded-full bg-blue-50 dark:bg-blue-900/20 mb-2">
              <BookOpen className="w-5 h-5 text-blue-600 dark:text-blue-400" />
            </div>
            <p className="text-lg font-bold text-gray-900 dark:text-white">{path.total_courses}</p>
            <p className="text-xs text-gray-500 dark:text-gray-400">{isAr ? 'دورات' : 'Courses'}</p>
          </div>
          <div className="text-center">
            <div className="flex items-center justify-center w-10 h-10 mx-auto rounded-full bg-purple-50 dark:bg-purple-900/20 mb-2">
              <Layers className="w-5 h-5 text-purple-600 dark:text-purple-400" />
            </div>
            <p className="text-lg font-bold text-gray-900 dark:text-white">{path.phases.length}</p>
            <p className="text-xs text-gray-500 dark:text-gray-400">{isAr ? 'مراحل' : 'Phases'}</p>
          </div>
        </div>

        {/* Progress (if current path) */}
        {isCurrentPath && myPath && (
          <div className="py-4">
            <div className="flex justify-between text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
              <span>{isAr ? 'تقدمك' : 'Your Progress'}</span>
              <span className="text-teal-600 dark:text-teal-400">{Math.round(myPath.progress_percentage)}%</span>
            </div>
            <Progress value={myPath.progress_percentage} className="h-3" />
            <p className="text-xs text-gray-500 dark:text-gray-400 mt-2">
              {myPath.completed_courses}/{myPath.total_courses} {isAr ? 'دورات مكتملة' : 'courses completed'} &middot; {isAr ? 'المرحلة' : 'Phase'} {myPath.current_phase}/{path.phases.length}
            </p>
          </div>
        )}

        {/* Phases breakdown */}
        <div className="space-y-4 py-2">
          <h4 className="text-sm font-bold uppercase tracking-wider text-gray-500 dark:text-gray-400">
            {isAr ? 'مراحل المسار' : 'Path Phases'}
          </h4>
          {path.phases.map((phase, idx) => {
            const isCompletedPhase = isCurrentPath && myPath && idx < (myPath.current_phase - 1);
            const isActivePhase = isCurrentPath && myPath && idx === (myPath.current_phase - 1);

            return (
              <motion.div
                key={idx}
                initial={{ opacity: 0, x: isAr ? 10 : -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: idx * 0.1 }}
                className={`rounded-xl border p-4 transition-colors ${
                  isActivePhase
                    ? 'border-teal-200 dark:border-teal-800 bg-teal-50/50 dark:bg-teal-900/10'
                    : isCompletedPhase
                    ? 'border-green-200 dark:border-green-800 bg-green-50/30 dark:bg-green-900/10'
                    : 'border-gray-200 dark:border-gray-700 bg-gray-50/50 dark:bg-gray-800/50'
                }`}
              >
                <div className="flex items-center gap-3 mb-3">
                  <div className={`w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold shrink-0 ${
                    isCompletedPhase
                      ? 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-300'
                      : isActivePhase
                      ? 'bg-teal-100 dark:bg-teal-900/30 text-teal-700 dark:text-teal-300'
                      : 'bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-400'
                  }`}>
                    {isCompletedPhase ? <CheckCircle2 className="w-4 h-4" /> : idx + 1}
                  </div>
                  <div className="flex-1 min-w-0">
                    <h5 className="text-sm font-semibold text-gray-900 dark:text-white truncate">
                      {phase.title}
                    </h5>
                    <p className="text-[10px] text-gray-500 dark:text-gray-400">
                      {phase.courses.length} {isAr ? 'دورات' : 'courses'}
                    </p>
                  </div>
                  {isActivePhase && (
                    <Badge variant="default" className="bg-teal-600 text-white text-[10px] shrink-0">
                      {isAr ? 'جاري' : 'Active'}
                    </Badge>
                  )}
                </div>

                {/* Course list */}
                <div className="space-y-1.5 ms-11">
                  {phase.courses.map((course) => (
                    <div
                      key={course.id}
                      className="flex items-center gap-2 text-sm text-gray-700 dark:text-gray-300"
                    >
                      <BookOpen className="w-3.5 h-3.5 text-gray-400 dark:text-gray-500 shrink-0" />
                      <span className="truncate">{course.title}</span>
                    </div>
                  ))}
                </div>
              </motion.div>
            );
          })}
        </div>

        {/* Action button */}
        <div className="pt-4 border-t border-gray-100 dark:border-gray-700">
          <button
            className="w-full py-3 px-6 bg-gradient-to-r from-teal-500 to-cyan-600 hover:from-teal-600 hover:to-cyan-700 text-white font-semibold rounded-xl shadow-md shadow-teal-200/50 dark:shadow-teal-900/30 transition-all duration-200 flex items-center justify-center gap-2"
          >
            {isCurrentPath ? (
              <>
                <Play className="w-5 h-5" />
                {isAr ? 'متابعة التعلم' : 'Continue Learning'}
              </>
            ) : (
              <>
                <Rocket className="w-5 h-5" />
                {isAr ? 'ابدأ هذا المسار' : 'Start This Path'}
              </>
            )}
          </button>
        </div>
      </DialogContent>
    </Dialog>
  );
}

// Main Page Component
export default function LearningPaths() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const { isAuthenticated } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const [selectedPath, setSelectedPath] = useState<LearningPath | null>(null);

  const difficulty = searchParams.get('difficulty') || '';
  const domain = searchParams.get('domain') || '';

  // Fetch all learning paths
  const { data: pathsData, isLoading: pathsLoading, isError: pathsError, refetch: refetchPaths } = useQuery({
    queryKey: ['learning-paths'],
    queryFn: () => client.get('/onboarding/learning-paths/'),
  });

  // Fetch user's current path (only if authenticated)
  const { data: myPathData } = useQuery({
    queryKey: ['my-learning-path'],
    queryFn: () => client.get('/onboarding/my-path/'),
    enabled: isAuthenticated,
  });

  const paths: LearningPath[] = pathsData?.data?.results || pathsData?.data || [];
  const myPath: MyPath | null = myPathData?.data || null;

  // Extract unique domains for filter
  const domains = useMemo(() => {
    const uniqueDomains = [...new Set(paths.map((p) => p.domain))];
    return uniqueDomains.sort();
  }, [paths]);

  // Filter paths
  const filteredPaths = useMemo(() => {
    let result = paths;
    if (difficulty) result = result.filter((p) => p.difficulty === difficulty);
    if (domain) result = result.filter((p) => p.domain === domain);
    return result;
  }, [paths, difficulty, domain]);

  const updateFilter = (key: string, value: string) => {
    const p = new URLSearchParams(searchParams);
    if (value) p.set(key, value);
    else p.delete(key);
    setSearchParams(p);
  };

  const isCurrentPath = (path: LearningPath) => myPath?.id === path.id;

  return (
    <div className="max-w-7xl mx-auto px-6 md:px-8 py-12 md:py-20" dir={isAr ? 'rtl' : 'ltr'}>
      <SEO
        title={isAr ? 'مسارات التعلم' : 'Learning Paths'}
        description={isAr
          ? 'رحلات منظمة من المبتدئ إلى الخبير. اختر مسارك وابدأ رحلة التعلم.'
          : 'Structured journeys from beginner to expert. Choose your learning path and start your journey.'}
        url="/learning-paths"
      />

      {/* Hero Section */}
      <motion.div
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-12"
      >
        <div className="relative bg-gradient-to-br from-teal-50 via-cyan-50 to-blue-50 dark:from-teal-950/20 dark:via-cyan-950/20 dark:to-blue-950/20 rounded-3xl p-8 md:p-12 border border-teal-100 dark:border-teal-900/30 overflow-hidden">
          {/* Background decoration */}
          <div className="absolute top-0 end-0 w-64 h-64 bg-gradient-to-br from-teal-200/30 to-cyan-200/20 dark:from-teal-800/10 dark:to-cyan-800/10 rounded-full -translate-y-1/2 translate-x-1/3 rtl:-translate-x-1/3 blur-3xl" />
          <div className="absolute bottom-0 start-0 w-48 h-48 bg-gradient-to-tr from-blue-200/20 to-teal-200/20 dark:from-blue-800/10 dark:to-teal-800/10 rounded-full translate-y-1/2 -translate-x-1/3 rtl:translate-x-1/3 blur-2xl" />

          <div className="relative">
            <div className="flex items-center gap-3 mb-4">
              <div className="w-12 h-12 bg-gradient-to-br from-teal-500 to-cyan-600 rounded-xl flex items-center justify-center shadow-lg shadow-teal-200/50 dark:shadow-teal-900/30">
                <Target className="w-6 h-6 text-white" />
              </div>
              <Badge variant="secondary" className="text-xs">
                {isAr ? 'مسارات منظمة' : 'Structured Journeys'}
              </Badge>
            </div>

            <h1 className="text-3xl md:text-4xl lg:text-5xl font-bold text-gray-900 dark:text-white mb-4">
              {isAr ? 'مسارات التعلم' : 'Learning Paths'}
            </h1>
            <p className="text-lg text-gray-600 dark:text-gray-400 max-w-2xl">
              {isAr
                ? 'رحلات منظمة من المبتدئ إلى الخبير. كل مسار يرشدك عبر مراحل متسلسلة من الدورات المختارة بعناية لتحقيق أهدافك المهنية.'
                : 'Structured journeys from beginner to expert. Each path guides you through sequential phases of carefully curated courses to achieve your professional goals.'}
            </p>

            {/* Stats pills */}
            <div className="flex flex-wrap gap-3 mt-6">
              <div className="inline-flex items-center gap-2 px-4 py-2 bg-white/70 dark:bg-gray-800/70 rounded-full border border-gray-200/60 dark:border-gray-700/60 text-sm font-medium text-gray-700 dark:text-gray-300">
                <GraduationCap className="w-4 h-4 text-teal-600 dark:text-teal-400" />
                {paths.length} {isAr ? 'مسارات متاحة' : 'paths available'}
              </div>
              <div className="inline-flex items-center gap-2 px-4 py-2 bg-white/70 dark:bg-gray-800/70 rounded-full border border-gray-200/60 dark:border-gray-700/60 text-sm font-medium text-gray-700 dark:text-gray-300">
                <Layers className="w-4 h-4 text-blue-600 dark:text-blue-400" />
                {domains.length} {isAr ? 'تخصصات' : 'domains'}
              </div>
            </div>
          </div>
        </div>
      </motion.div>

      {/* Active Path Banner (if user has one) */}
      <AnimatePresence>
        {isAuthenticated && myPath && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="mb-10"
          >
            <div className="bg-gradient-to-r from-teal-50 via-white to-cyan-50 dark:from-teal-950/20 dark:via-gray-800 dark:to-cyan-950/20 border border-teal-200 dark:border-teal-800/50 rounded-2xl p-6 shadow-sm">
              <div className="flex flex-col md:flex-row items-start md:items-center gap-4">
                <div className="w-12 h-12 bg-teal-100 dark:bg-teal-900/30 rounded-xl flex items-center justify-center shrink-0">
                  <Rocket className="w-6 h-6 text-teal-600 dark:text-teal-400" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-xs font-bold uppercase tracking-wider text-teal-600 dark:text-teal-400 mb-1">
                    {isAr ? 'مسارك الحالي' : 'Your Active Path'}
                  </p>
                  <h3 className="text-lg font-semibold text-gray-900 dark:text-white truncate">
                    {isAr ? myPath.title_ar || myPath.title : myPath.title}
                  </h3>
                  <div className="flex items-center gap-4 mt-2">
                    <div className="flex-1 max-w-xs">
                      <Progress value={myPath.progress_percentage} className="h-2" />
                    </div>
                    <span className="text-sm font-semibold text-teal-700 dark:text-teal-400 shrink-0">
                      {Math.round(myPath.progress_percentage)}%
                    </span>
                  </div>
                  <p className="text-xs text-gray-500 dark:text-gray-400 mt-1">
                    {isAr ? 'المرحلة' : 'Phase'} {myPath.current_phase}/{myPath.phases.length} &middot; {myPath.completed_courses}/{myPath.total_courses} {isAr ? 'دورات مكتملة' : 'completed'}
                  </p>
                </div>
                <button
                  onClick={() => setSelectedPath(myPath)}
                  className="px-5 py-2.5 bg-teal-600 hover:bg-teal-700 text-white font-medium rounded-xl transition-colors flex items-center gap-2 shrink-0"
                >
                  <Play className="w-4 h-4" />
                  {isAr ? 'متابعة' : 'Continue'}
                </button>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Filters */}
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.1 }}
        className="mb-8"
      >
        {/* Domain filter */}
        <div className="mb-4">
          <h3 className="text-xs font-bold uppercase tracking-wider text-gray-500 dark:text-gray-400 mb-3">
            {isAr ? 'التخصص' : 'Domain'}
          </h3>
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => updateFilter('domain', '')}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition ${
                !domain
                  ? 'bg-teal-600 text-white shadow-sm'
                  : 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-200 hover:bg-gray-200 dark:hover:bg-gray-700'
              }`}
            >
              {isAr ? 'الكل' : 'All'}
            </button>
            {domains.map((d) => (
              <button
                key={d}
                onClick={() => updateFilter('domain', domain === d ? '' : d)}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition capitalize ${
                  domain === d
                    ? 'bg-teal-600 text-white shadow-sm'
                    : 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-200 hover:bg-gray-200 dark:hover:bg-gray-700'
                }`}
              >
                {d}
              </button>
            ))}
          </div>
        </div>

        {/* Difficulty filter */}
        <div>
          <h3 className="text-xs font-bold uppercase tracking-wider text-gray-500 dark:text-gray-400 mb-3">
            {isAr ? 'المستوى' : 'Difficulty'}
          </h3>
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => updateFilter('difficulty', '')}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition ${
                !difficulty
                  ? 'bg-teal-600 text-white shadow-sm'
                  : 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-200 hover:bg-gray-200 dark:hover:bg-gray-700'
              }`}
            >
              {isAr ? 'الكل' : 'All'}
            </button>
            {(['beginner', 'intermediate', 'advanced'] as const).map((d) => (
              <button
                key={d}
                onClick={() => updateFilter('difficulty', difficulty === d ? '' : d)}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition ${
                  difficulty === d
                    ? 'bg-teal-600 text-white shadow-sm'
                    : 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-200 hover:bg-gray-200 dark:hover:bg-gray-700'
                }`}
              >
                {isAr ? difficultyConfig[d].labelAr : difficultyConfig[d].label}
              </button>
            ))}
          </div>
        </div>
      </motion.div>

      {/* Results count */}
      <p className="text-sm text-gray-500 dark:text-gray-400 mb-6">
        {isAr
          ? `عرض ${filteredPaths.length} مسار`
          : `Showing ${filteredPaths.length} learning ${filteredPaths.length === 1 ? 'path' : 'paths'}`}
      </p>

      {/* Grid */}
      {pathsLoading ? (
        <SkeletonGrid count={6} CardComponent={PathCardSkeleton} />
      ) : pathsError && !pathsData ? (
        <QueryErrorState onRetry={refetchPaths} testId="paths-error" />
      ) : filteredPaths.length === 0 ? (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="text-center py-20"
        >
          <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-gray-100 dark:bg-gray-800 flex items-center justify-center">
            <GraduationCap className="w-8 h-8 text-gray-400 dark:text-gray-500" />
          </div>
          <p className="text-lg font-medium text-gray-900 dark:text-white mb-1">
            {isAr ? 'لا توجد مسارات' : 'No learning paths found'}
          </p>
          <p className="text-sm text-gray-500 dark:text-gray-400">
            {isAr ? 'جرب تعديل الفلاتر' : 'Try adjusting your filters'}
          </p>
        </motion.div>
      ) : (
        <motion.div
          variants={container}
          initial="hidden"
          animate="show"
          className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6"
        >
          {filteredPaths.map((path) => (
            <PathCard
              key={path.id}
              path={path}
              isCurrentPath={isCurrentPath(path)}
              myPath={myPath}
              onSelect={setSelectedPath}
              isAr={isAr}
            />
          ))}
        </motion.div>
      )}

      {/* Detail Modal */}
      <PathDetailModal
        path={selectedPath}
        isCurrentPath={selectedPath ? isCurrentPath(selectedPath) : false}
        myPath={myPath}
        open={!!selectedPath}
        onClose={() => setSelectedPath(null)}
        isAr={isAr}
      />
    </div>
  );
}
