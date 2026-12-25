import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import QueryErrorState from '@/components/QueryErrorState';
import { useState, useEffect } from 'react';
import { gamificationApi } from '@/api';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Progress } from '@/components/ui/progress';
import { useAuth } from '@/contexts/AuthContext';
import { motion } from 'framer-motion';
import {
  Target,
  Clock,
  Users,
  Zap,
  Trophy,
  Calendar,
  ChevronRight,
  Lock,
  CheckCircle2,
  Flame,
  Timer,
  Star,
} from 'lucide-react';

// ─── Types ──────────────────────────────────────────────────────────────────────

interface ChallengeProgress {
  current_value: number;
  completed: boolean;
  joined_at: string;
}

interface Challenge {
  id: number;
  title: string;
  title_ar: string;
  description: string;
  description_ar: string;
  challenge_type: 'daily' | 'weekly' | 'monthly' | 'seasonal' | 'custom';
  status: 'active' | 'upcoming' | 'completed' | 'expired';
  start_date: string;
  end_date: string;
  target_value: number;
  reward_xp: number;
  reward_badge?: string;
  participants_count: number;
  my_progress: ChallengeProgress | null;
}

// ─── Helpers ────────────────────────────────────────────────────────────────────

const challengeTypeColors: Record<string, string> = {
  daily: 'bg-blue-100 text-blue-800 border-blue-200',
  weekly: 'bg-purple-100 text-purple-800 border-purple-200',
  monthly: 'bg-amber-100 text-amber-800 border-amber-200',
  seasonal: 'bg-green-100 text-green-800 border-green-200',
  custom: 'bg-gray-100 text-gray-800 border-gray-200',
};

const challengeTypeIcons: Record<string, React.ReactNode> = {
  daily: <Flame className="w-3 h-3" />,
  weekly: <Calendar className="w-3 h-3" />,
  monthly: <Star className="w-3 h-3" />,
  seasonal: <Trophy className="w-3 h-3" />,
  custom: <Target className="w-3 h-3" />,
};

function useCountdown(endDate: string, expiredLabel: string = 'Expired') {
  const [timeLeft, setTimeLeft] = useState('');

  useEffect(() => {
    function calculate() {
      const now = new Date().getTime();
      const end = new Date(endDate).getTime();
      const diff = end - now;

      if (diff <= 0) {
        setTimeLeft(expiredLabel);
        return;
      }

      const days = Math.floor(diff / (1000 * 60 * 60 * 24));
      const hours = Math.floor((diff % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
      const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));

      if (days > 0) {
        setTimeLeft(`${days}d ${hours}h`);
      } else if (hours > 0) {
        setTimeLeft(`${hours}h ${minutes}m`);
      } else {
        setTimeLeft(`${minutes}m`);
      }
    }

    calculate();
    const interval = setInterval(calculate, 60000);
    return () => clearInterval(interval);
  }, [endDate, expiredLabel]);

  return timeLeft;
}

// ─── Components ─────────────────────────────────────────────────────────────────

function ChallengeCard({
  challenge,
  isAr,
  onJoin,
  isJoining,
}: {
  challenge: Challenge;
  isAr: boolean;
  onJoin: (id: number) => void;
  isJoining: boolean;
}) {
  const { t } = useTranslation();
  const timeLeft = useCountdown(challenge.end_date, t('challenges.expired'));
  const title = isAr && challenge.title_ar ? challenge.title_ar : challenge.title;
  const description = isAr && challenge.description_ar ? challenge.description_ar : challenge.description;
  const isJoined = challenge.my_progress !== null;
  const progressPercent = isJoined
    ? Math.min(100, Math.round((challenge.my_progress!.current_value / challenge.target_value) * 100))
    : 0;
  const isCompleted = challenge.my_progress?.completed || false;

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
    >
      <Card className="overflow-hidden hover:shadow-lg transition-shadow duration-300 h-full">
        {/* Type color stripe */}
        <div
          className={`h-1.5 ${
            challenge.challenge_type === 'daily'
              ? 'bg-blue-500'
              : challenge.challenge_type === 'weekly'
              ? 'bg-purple-500'
              : challenge.challenge_type === 'monthly'
              ? 'bg-amber-500'
              : challenge.challenge_type === 'seasonal'
              ? 'bg-green-500'
              : 'bg-gray-500'
          }`}
        />
        <CardContent className="pt-4 pb-4">
          {/* Header row */}
          <div className="flex items-start justify-between mb-3">
            <div className="flex-1 min-w-0">
              <h3 className="font-semibold text-gray-900 dark:text-white text-sm line-clamp-1">
                {title}
              </h3>
              <p className="text-xs text-gray-500 dark:text-gray-400 line-clamp-2 mt-1">
                {description}
              </p>
            </div>
            <Badge
              variant="outline"
              className={`text-xs shrink-0 ms-2 ${challengeTypeColors[challenge.challenge_type]}`}
            >
              {challengeTypeIcons[challenge.challenge_type]}
              <span className="ms-1 capitalize">{challenge.challenge_type}</span>
            </Badge>
          </div>

          {/* Stats row */}
          <div className="flex items-center gap-4 text-xs text-gray-600 dark:text-gray-400 mb-3">
            <span className="flex items-center gap-1">
              <Users className="w-3.5 h-3.5" />
              {challenge.participants_count}
            </span>
            <span className="flex items-center gap-1">
              <Zap className="w-3.5 h-3.5 text-amber-500" />
              {challenge.reward_xp} XP
            </span>
            {challenge.status === 'active' && (
              <span className="flex items-center gap-1">
                <Timer className="w-3.5 h-3.5" />
                {timeLeft}
              </span>
            )}
            {challenge.status === 'upcoming' && (
              <span className="flex items-center gap-1">
                <Clock className="w-3.5 h-3.5" />
                {t('challenges.starts')} {new Date(challenge.start_date).toLocaleDateString()}
              </span>
            )}
          </div>

          {/* Progress bar (if joined) */}
          {isJoined && !isCompleted && (
            <div className="mb-3">
              <div className="flex justify-between text-xs mb-1">
                <span className="text-gray-600 dark:text-gray-400">{t('challenges.progress')}</span>
                <span className="font-medium text-teal-600">
                  {challenge.my_progress!.current_value}/{challenge.target_value}
                </span>
              </div>
              <Progress value={progressPercent} className="h-2" />
            </div>
          )}

          {/* Completed badge */}
          {isCompleted && (
            <div className="mb-3">
              <Badge className="bg-green-50 text-green-700 border-green-200 w-full justify-center py-1.5">
                <CheckCircle2 className="w-3.5 h-3.5 me-1" />
                {t('challenges.completedBadge')}
              </Badge>
            </div>
          )}

          {/* Reward badge info */}
          {challenge.reward_badge && (
            <div className="flex items-center gap-1 text-xs text-gray-500 dark:text-gray-400 mb-3">
              <Trophy className="w-3 h-3" />
              <span>{t('challenges.badgeReward')}</span>
            </div>
          )}

          {/* Action button */}
          {challenge.status === 'active' && !isJoined && (
            <Button
              size="sm"
              className="w-full bg-teal-600 hover:bg-teal-700 text-white text-xs"
              onClick={() => onJoin(challenge.id)}
              disabled={isJoining}
            >
              {isJoining ? t('challenges.joining') : t('challenges.joinChallenge')}
            </Button>
          )}
          {challenge.status === 'active' && isJoined && !isCompleted && (
            <Badge className="bg-teal-50 text-teal-700 border-teal-200 w-full justify-center py-1.5">
              <ChevronRight className="w-3.5 h-3.5 me-1" />
              {t('challenges.inProgress')} — {progressPercent}%
            </Badge>
          )}
          {challenge.status === 'upcoming' && (
            <Badge className="bg-gray-50 text-gray-600 border-gray-200 w-full justify-center py-1.5 dark:bg-gray-800 dark:text-gray-300 dark:border-gray-700">
              <Calendar className="w-3.5 h-3.5 me-1" />
              {t('challenges.startingSoon')}
            </Badge>
          )}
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
        <div className="h-10 bg-gray-200 dark:bg-gray-700 rounded w-80 mb-6" />
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {[1, 2, 3, 4, 5, 6].map(i => (
            <div key={i} className="h-48 bg-gray-200 dark:bg-gray-700 rounded-xl" />
          ))}
        </div>
      </div>
    </div>
  );
}

function EmptyState({ message, icon }: { message: string; icon: string }) {
  const { t } = useTranslation();
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="text-center py-16"
    >
      <div className="w-20 h-20 bg-gray-100 dark:bg-gray-800 rounded-full flex items-center justify-center mx-auto mb-4">
        <span className="text-4xl">{icon}</span>
      </div>
      <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">{t('challenges.noChallenges')}</h3>
      <p className="text-gray-600 dark:text-gray-300">{message}</p>
    </motion.div>
  );
}

function LoginPrompt() {
  const { t } = useTranslation();
  return (
    <div className="container mx-auto px-4 py-8">
      <div className="text-center py-20">
        <div className="w-20 h-20 bg-gray-100 dark:bg-gray-800 rounded-full flex items-center justify-center mx-auto mb-4">
          <Lock className="w-8 h-8 text-gray-400" />
        </div>
        <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">{t('challenges.loginTitle')}</h2>
        <p className="text-gray-600 dark:text-gray-300 mb-6">
          {t('challenges.loginDesc')}
        </p>
        <Button
          className="bg-teal-600 hover:bg-teal-700 text-white"
          onClick={() => (window.location.href = '/login')}
        >
          {t('challenges.signIn')}
        </Button>
      </div>
    </div>
  );
}

// ─── Main Page ──────────────────────────────────────────────────────────────────

export default function Challenges() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const { user, isAuthenticated } = useAuth();
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState('active');

  // Fetch active challenges
  const { data: activeData, isLoading: activeLoading, isError: activeError, refetch: refetchActive } = useQuery({
    queryKey: ['challenges', 'active'],
    queryFn: () => gamificationApi.fetchGlobalChallenges('active'),
  });

  // Fetch upcoming challenges
  const { data: upcomingData, isLoading: upcomingLoading } = useQuery({
    queryKey: ['challenges', 'scheduled'],
    queryFn: () => gamificationApi.fetchGlobalChallenges('scheduled'),
  });

  // Fetch completed challenges
  const { data: completedData, isLoading: completedLoading } = useQuery({
    queryKey: ['challenges', 'completed'],
    queryFn: () => gamificationApi.fetchGlobalChallenges('completed'),
  });

  // Fetch my challenges (only if authenticated)
  const { data: myData, isLoading: myLoading } = useQuery({
    queryKey: ['challenges', 'my'],
    queryFn: () => gamificationApi.fetchMyChallenges(),
    enabled: isAuthenticated,
  });

  // Join mutation
  const joinMutation = useMutation({
    mutationFn: (id: number) => gamificationApi.joinChallenge(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['challenges'] });
    },
  });

  const extractChallenges = (data: any): Challenge[] => {
    if (!data?.data) return [];
    const raw = data.data;
    if (Array.isArray(raw)) return raw;
    if (raw.results && Array.isArray(raw.results)) return raw.results;
    return [];
  };

  const activeChallenges = extractChallenges(activeData);
  const upcomingChallenges = extractChallenges(upcomingData);
  const completedChallenges = extractChallenges(completedData);
  const myChallenges = extractChallenges(myData);

  const isLoading = activeLoading && upcomingLoading && completedLoading;

  if (isLoading) {
    return <LoadingSkeleton />;
  }

  if (!isAuthenticated) {
    return (
      <>
        <SEO
          title={t('challenges.title')}
          description={t('challenges.seoDesc')}
          url="/challenges"
        />
        <LoginPrompt />
      </>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8" dir={isAr ? 'rtl' : 'ltr'}>
      <SEO
        title={t('challenges.title')}
        description={t('challenges.seoDesc')}
        url="/challenges"
      />

      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-8"
      >
        <div className="flex items-center gap-3 mb-2">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-amber-400 to-orange-500 flex items-center justify-center">
            <Target className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
              {isAr ? 'التحديات' : 'Challenges'}
            </h1>
            <p className="text-gray-600 dark:text-gray-300">
              {isAr ? 'شارك في التحديات واكسب مكافآت' : 'Compete and earn rewards'}
            </p>
          </div>
        </div>
      </motion.div>

      {/* Summary Stats */}
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8"
      >
        <Card>
          <CardContent className="pt-4 pb-4 text-center">
            <Flame className="w-6 h-6 text-orange-500 mx-auto mb-1" />
            <p className="text-2xl font-bold text-gray-900 dark:text-white">{activeChallenges.length}</p>
            <p className="text-xs text-gray-500 dark:text-gray-400">{isAr ? 'نشطة' : 'Active'}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-4 pb-4 text-center">
            <Target className="w-6 h-6 text-teal-500 mx-auto mb-1" />
            <p className="text-2xl font-bold text-gray-900 dark:text-white">{myChallenges.length}</p>
            <p className="text-xs text-gray-500 dark:text-gray-400">{isAr ? 'تحدياتي' : 'Joined'}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-4 pb-4 text-center">
            <CheckCircle2 className="w-6 h-6 text-green-500 mx-auto mb-1" />
            <p className="text-2xl font-bold text-gray-900 dark:text-white">
              {myChallenges.filter((c: Challenge) => c.my_progress?.completed).length}
            </p>
            <p className="text-xs text-gray-500 dark:text-gray-400">{isAr ? 'مكتملة' : 'Completed'}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-4 pb-4 text-center">
            <Zap className="w-6 h-6 text-amber-500 mx-auto mb-1" />
            <p className="text-2xl font-bold text-gray-900 dark:text-white">
              {myChallenges
                .filter((c: Challenge) => c.my_progress?.completed)
                .reduce((sum: number, c: Challenge) => sum + c.reward_xp, 0)}
            </p>
            <p className="text-xs text-gray-500 dark:text-gray-400">{isAr ? 'مكافآت XP' : 'XP Earned'}</p>
          </CardContent>
        </Card>
      </motion.div>

      {/* Tabs */}
      <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
        <TabsList className="mb-6 w-full md:w-auto">
          <TabsTrigger value="active" className="flex items-center gap-1">
            <Flame className="w-4 h-4" />
            <span>{isAr ? 'نشطة' : 'Active'}</span>
            {activeChallenges.length > 0 && (
              <Badge variant="secondary" className="ms-1 text-xs px-1.5 py-0">
                {activeChallenges.length}
              </Badge>
            )}
          </TabsTrigger>
          <TabsTrigger value="my" className="flex items-center gap-1">
            <Target className="w-4 h-4" />
            <span>{isAr ? 'تحدياتي' : 'My Challenges'}</span>
          </TabsTrigger>
          <TabsTrigger value="upcoming" className="flex items-center gap-1">
            <Calendar className="w-4 h-4" />
            <span>{isAr ? 'قادمة' : 'Upcoming'}</span>
          </TabsTrigger>
          <TabsTrigger value="completed" className="flex items-center gap-1">
            <CheckCircle2 className="w-4 h-4" />
            <span>{isAr ? 'مكتملة' : 'Completed'}</span>
          </TabsTrigger>
        </TabsList>

        {/* Active Tab */}
        <TabsContent value="active">
          {activeLoading ? (
            <LoadingSkeleton />
          ) : activeError && !activeData ? (
            <QueryErrorState onRetry={refetchActive} testId="challenges-error" />
          ) : activeChallenges.length === 0 ? (
            <EmptyState
              icon="🔥"
              message={isAr ? 'لا توجد تحديات نشطة حاليا. تحقق لاحقا!' : 'No active challenges right now. Check back soon!'}
            />
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {activeChallenges.map((challenge: Challenge) => (
                <ChallengeCard
                  key={challenge.id}
                  challenge={challenge}
                  isAr={isAr}
                  onJoin={(id) => joinMutation.mutate(id)}
                  isJoining={joinMutation.isPending}
                />
              ))}
            </div>
          )}
        </TabsContent>

        {/* My Challenges Tab */}
        <TabsContent value="my">
          {myLoading ? (
            <LoadingSkeleton />
          ) : myChallenges.length === 0 ? (
            <EmptyState
              icon="🎯"
              message={isAr ? 'لم تنضم لأي تحدي بعد. استكشف التحديات النشطة!' : "You haven't joined any challenges yet. Explore active challenges!"}
            />
          ) : (
            <div className="space-y-4">
              {myChallenges.map((challenge: Challenge) => {
                const progress = challenge.my_progress;
                const percent = progress
                  ? Math.min(100, Math.round((progress.current_value / challenge.target_value) * 100))
                  : 0;
                const title = isAr && challenge.title_ar ? challenge.title_ar : challenge.title;

                return (
                  <motion.div
                    key={challenge.id}
                    initial={{ opacity: 0, x: isAr ? 12 : -12 }}
                    animate={{ opacity: 1, x: 0 }}
                    transition={{ duration: 0.3 }}
                  >
                    <Card className="overflow-hidden">
                      <CardContent className="pt-4 pb-4">
                        <div className="flex items-center justify-between mb-2">
                          <div className="flex items-center gap-2">
                            <Badge
                              variant="outline"
                              className={`text-xs ${challengeTypeColors[challenge.challenge_type]}`}
                            >
                              {challengeTypeIcons[challenge.challenge_type]}
                              <span className="ms-1 capitalize">{challenge.challenge_type}</span>
                            </Badge>
                            <h3 className="font-semibold text-gray-900 dark:text-white text-sm">
                              {title}
                            </h3>
                          </div>
                          <div className="flex items-center gap-2">
                            <span className="text-xs text-amber-600 font-medium flex items-center gap-1">
                              <Zap className="w-3 h-3" />
                              {challenge.reward_xp} XP
                            </span>
                            {progress?.completed && (
                              <Badge className="bg-green-50 text-green-700 border-green-200 text-xs">
                                <CheckCircle2 className="w-3 h-3 me-1" />
                                {t('challenges.done')}
                              </Badge>
                            )}
                          </div>
                        </div>

                        {/* Progress section */}
                        <div className="mt-3">
                          <div className="flex justify-between text-xs mb-1.5">
                            <span className="text-gray-500 dark:text-gray-400">
                              {isAr ? 'التقدم' : 'Progress'}
                            </span>
                            <span className="font-medium text-teal-600">
                              {progress?.current_value || 0}/{challenge.target_value} ({percent}%)
                            </span>
                          </div>
                          <Progress value={percent} className="h-2.5" />
                        </div>

                        {/* Meta info */}
                        <div className="flex items-center gap-4 mt-3 text-xs text-gray-500 dark:text-gray-400">
                          <span className="flex items-center gap-1">
                            <Users className="w-3 h-3" />
                            {challenge.participants_count} {t('challenges.participants')}
                          </span>
                          {progress?.joined_at && (
                            <span className="flex items-center gap-1">
                              <Calendar className="w-3 h-3" />
                              {t('challenges.joinedOn')} {new Date(progress.joined_at).toLocaleDateString()}
                            </span>
                          )}
                        </div>
                      </CardContent>
                    </Card>
                  </motion.div>
                );
              })}
            </div>
          )}
        </TabsContent>

        {/* Upcoming Tab */}
        <TabsContent value="upcoming">
          {upcomingLoading ? (
            <LoadingSkeleton />
          ) : upcomingChallenges.length === 0 ? (
            <EmptyState
              icon="📅"
              message={isAr ? 'لا توجد تحديات قادمة مجدولة بعد.' : 'No upcoming challenges scheduled yet.'}
            />
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {upcomingChallenges.map((challenge: Challenge) => (
                <ChallengeCard
                  key={challenge.id}
                  challenge={challenge}
                  isAr={isAr}
                  onJoin={(id) => joinMutation.mutate(id)}
                  isJoining={joinMutation.isPending}
                />
              ))}
            </div>
          )}
        </TabsContent>

        {/* Completed Tab */}
        <TabsContent value="completed">
          {completedLoading ? (
            <LoadingSkeleton />
          ) : completedChallenges.length === 0 ? (
            <EmptyState
              icon="✅"
              message={isAr ? 'لا توجد تحديات مكتملة بعد.' : 'No completed challenges yet.'}
            />
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {completedChallenges.map((challenge: Challenge) => {
                const title = isAr && challenge.title_ar ? challenge.title_ar : challenge.title;
                const wasCompleted = challenge.my_progress?.completed || false;

                return (
                  <motion.div
                    key={challenge.id}
                    initial={{ opacity: 0, y: 12 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.3 }}
                  >
                    <Card className={`overflow-hidden ${wasCompleted ? 'border-green-200' : 'opacity-75'}`}>
                      <CardContent className="pt-4 pb-4">
                        <div className="flex items-start justify-between mb-2">
                          <h3 className="font-semibold text-gray-900 dark:text-white text-sm">
                            {title}
                          </h3>
                          {wasCompleted ? (
                            <Badge className="bg-green-50 text-green-700 border-green-200 text-xs shrink-0">
                              <CheckCircle2 className="w-3 h-3 me-1" />
                              {t('challenges.completed')}
                            </Badge>
                          ) : (
                            <Badge className="bg-gray-50 text-gray-600 border-gray-200 text-xs shrink-0 dark:bg-gray-800 dark:text-gray-400">
                              {t('challenges.missed')}
                            </Badge>
                          )}
                        </div>

                        <div className="flex items-center gap-3 text-xs text-gray-500 dark:text-gray-400 mb-2">
                          <Badge
                            variant="outline"
                            className={`text-xs ${challengeTypeColors[challenge.challenge_type]}`}
                          >
                            <span className="capitalize">{challenge.challenge_type}</span>
                          </Badge>
                          <span className="flex items-center gap-1">
                            <Users className="w-3 h-3" />
                            {challenge.participants_count}
                          </span>
                          <span className="flex items-center gap-1">
                            <Zap className="w-3 h-3 text-amber-500" />
                            {challenge.reward_xp} XP
                          </span>
                        </div>

                        {challenge.my_progress && (
                          <div className="mt-2">
                            <div className="flex justify-between text-xs mb-1">
                              <span className="text-gray-500 dark:text-gray-400">{t('challenges.finalResult')}</span>
                              <span className="font-medium">
                                {challenge.my_progress.current_value}/{challenge.target_value}
                              </span>
                            </div>
                            <Progress
                              value={Math.min(
                                100,
                                Math.round(
                                  (challenge.my_progress.current_value / challenge.target_value) * 100
                                )
                              )}
                              className="h-2"
                            />
                          </div>
                        )}

                        <p className="text-xs text-gray-400 mt-2">
                          {t('challenges.ended')} {new Date(challenge.end_date).toLocaleDateString()}
                        </p>
                      </CardContent>
                    </Card>
                  </motion.div>
                );
              })}
            </div>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}
