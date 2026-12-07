import { useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { Navigate } from 'react-router-dom';
import { gamificationApi, domainsApi, LeaderboardEntry, Domain, type NearbyLeaderboardResponse } from '@/api';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { useAuth } from '@/contexts/AuthContext';
import LeaderboardOptOutSwitch from '@/components/LeaderboardOptOutSwitch';
import { entryDisplayName, isSelfEntry } from '@/lib/leaderboardEntry';
import { Flame, Target, Clock, Users, Zap } from 'lucide-react';

// Rank badge component
function RankBadge({ rank }: { rank: number }) {
  if (rank === 1) {
    return <span className="text-2xl">🥇</span>;
  }
  if (rank === 2) {
    return <span className="text-2xl">🥈</span>;
  }
  if (rank === 3) {
    return <span className="text-2xl">🥉</span>;
  }
  return (
    <span className="w-8 h-8 rounded-full bg-gray-100 dark:bg-gray-800 flex items-center justify-center font-bold text-gray-600 dark:text-gray-300 dark:text-gray-300">
      {rank}
    </span>
  );
}

// Level badge colors
const levelColors: Record<string, string> = {
  'Beginner': 'bg-green-100 text-green-800 border-green-200',
  'Intermediate': 'bg-blue-100 text-blue-800 border-blue-200',
  'Advanced': 'bg-purple-100 text-purple-800 border-purple-200',
  'Expert': 'bg-amber-100 text-amber-800 border-amber-200',
  'Master': 'bg-red-100 text-red-800 border-red-200',
};

// Get level color
function getLevelColor(levelTitle: string): string {
  for (const [key, value] of Object.entries(levelColors)) {
    if (levelTitle.toLowerCase().includes(key.toLowerCase())) {
      return value;
    }
  }
  return 'bg-gray-100 dark:bg-gray-800 text-gray-800 dark:text-gray-100 border-gray-200';
}

// Avatar component
function UserAvatar({ username, avatar }: { username: string; avatar?: string }) {
  if (avatar) {
    return (
      <img
        src={avatar}
        alt={username}
        className="w-10 h-10 rounded-full object-cover"
        loading="lazy"
        decoding="async"
      />
    );
  }
  return (
    <div className="w-10 h-10 rounded-full bg-gradient-to-br from-teal-400 to-blue-500 flex items-center justify-center text-white font-bold">
      {username.charAt(0).toUpperCase()}
    </div>
  );
}

// Leaderboard row component
function LeaderboardRow({
  entry,
  isCurrentUser
}: {
  entry: LeaderboardEntry;
  isCurrentUser: boolean;
}) {
  const { t } = useTranslation();
  return (
    <div 
      className={`flex items-center gap-4 p-4 rounded-lg transition ${
        isCurrentUser 
          ? 'bg-teal-50 border-2 border-teal-300 ring-2 ring-teal-100' 
          : 'bg-white dark:bg-gray-800 hover:bg-gray-50 dark:bg-gray-900 border border-gray-200'
      }`}
    >
      {/* Rank */}
      <div className="w-12 flex justify-center shrink-0">
        <RankBadge rank={entry.rank} />
      </div>
      
      {/* User info */}
      <div className="flex items-center gap-3 flex-1 min-w-0">
        <UserAvatar username={entryDisplayName(entry)} avatar={entry.user.avatar} />
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <span className="font-semibold text-gray-900 dark:text-white truncate">
              {entryDisplayName(entry)}
            </span>
            {isCurrentUser && (
              <Badge className="bg-teal-100 text-teal-800 border-teal-200 text-xs">
                {t('leaderboard.you')}
              </Badge>
            )}
          </div>
          <Badge 
            variant="outline" 
            className={`text-xs mt-1 ${getLevelColor(entry.level_title)}`}
          >
            {t('leaderboard.level')} {entry.current_level} • {entry.level_title}
          </Badge>
        </div>
      </div>
      
      {/* Stats */}
      <div className="flex items-center gap-6 shrink-0">
        <div className="text-center">
          <p className="font-bold text-amber-600">{entry.total_xp.toLocaleString()}</p>
          <p className="text-xs text-gray-500 dark:text-gray-400 dark:text-gray-400">{t('leaderboard.xp')}</p>
        </div>
        <div className="text-center hidden sm:block">
          <p className="font-bold text-gray-700 dark:text-gray-200 dark:text-gray-200">{entry.badges_count}</p>
          <p className="text-xs text-gray-500 dark:text-gray-400 dark:text-gray-400">{t('leaderboard.badges')}</p>
        </div>
        <div className="text-center hidden md:block">
          <p className="font-bold text-gray-700 dark:text-gray-200 dark:text-gray-200">{entry.courses_completed}</p>
          <p className="text-xs text-gray-500 dark:text-gray-400 dark:text-gray-400">{t('leaderboard.courses')}</p>
        </div>
      </div>
    </div>
  );
}

// "Around you": the caller with up to 5 learners above and below (rank, name, XP only)
function NearbyBoard({ data }: { data: NearbyLeaderboardResponse }) {
  const { t } = useTranslation();
  if (data.hidden) {
    return <p role="status" className="text-center py-12 text-gray-600 dark:text-gray-300">{t('leaderboard.hiddenFromBoard')}</p>;
  }
  return (
    <ol className="space-y-3" data-testid="nearby-board">
      {data.leaderboard.map(entry => {
        const name = entry.user.display_name || entry.user.username || `#${entry.rank}`;
        return (
          <li
            key={`${entry.rank}-${name}`}
            aria-current={entry.is_self ? 'true' : undefined}
            className={`flex items-center gap-4 p-4 rounded-lg ${
              entry.is_self ? 'bg-teal-50 border-2 border-teal-300 ring-2 ring-teal-100' : 'bg-white dark:bg-gray-800 border border-gray-200'
            }`}
          >
            <div className="w-12 flex justify-center shrink-0"><RankBadge rank={entry.rank} /></div>
            <span className="flex-1 min-w-0 truncate font-semibold text-gray-900 dark:text-white">
              {name}
              {entry.is_self && (
                <Badge className="ms-2 bg-teal-100 text-teal-800 border-teal-200 text-xs">{t('leaderboard.you')}</Badge>
              )}
            </span>
            <div className="text-center shrink-0">
              <p className="font-bold text-amber-600">{entry.total_xp.toLocaleString()}</p>
              <p className="text-xs text-gray-500 dark:text-gray-400">{t('leaderboard.xp')}</p>
            </div>
          </li>
        );
      })}
    </ol>
  );
}

// User rank card (sticky at top)
function UserRankCard({
  rank,
  totalXp,
  currentLevel,
  levelTitle,
  username
}: {
  rank: number;
  totalXp: number;
  currentLevel: number;
  levelTitle?: string;
  username: string;
}) {
  const { t } = useTranslation();
  return (
    <Card className="border-teal-200 bg-gradient-to-r from-teal-50 to-blue-50 sticky top-4 z-10 shadow-md">
      <CardContent className="pt-4">
        <div className="flex items-center gap-4">
          <div className="w-12 h-12 rounded-full bg-teal-500 flex items-center justify-center text-white font-bold text-lg">
            #{rank}
          </div>
          <div className="flex-1">
            <p className="text-sm text-gray-600 dark:text-gray-300 dark:text-gray-300">{t('leaderboard.yourPosition')}</p>
            <p className="font-semibold text-gray-900 dark:text-white dark:text-white">{username}</p>
          </div>
          <div className="flex items-center gap-4">
            <div className="text-center">
              <p className="font-bold text-xl text-amber-600">{totalXp.toLocaleString()}</p>
              <p className="text-xs text-gray-500 dark:text-gray-400 dark:text-gray-400">{t('leaderboard.totalXP')}</p>
            </div>
            <div className="text-center">
              <p className="font-bold text-xl text-teal-600">{currentLevel}</p>
              <p className="text-xs text-gray-500 dark:text-gray-400 dark:text-gray-400">{levelTitle || t('leaderboard.level')}</p>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

// Map ASCII icon names (e.g. Lucide names) to emoji equivalents
const ICON_NAME_TO_EMOJI: Record<string, string> = {
  box: '📦',
  briefcase: '💼',
  code: '💻',
  chart: '📊',
  'trending-up': '📈',
  palette: '🎨',
  shield: '🔒',
  cloud: '☁️',
  smartphone: '📱',
  globe: '🌐',
  zap: '⚡',
  book: '📖',
  rocket: '🚀',
  target: '🎯',
  users: '👥',
  'dollar-sign': '💰',
  cpu: '🤖',
  database: '💾',
  package: '📦',
  clipboard: '📋',
};

/** Returns the icon as-is if it's already an emoji, or maps an icon name to emoji */
function resolveIcon(icon: string | undefined | null): string | null {
  if (!icon) return null;
  const trimmed = icon.trim();
  if (!trimmed) return null;
  // If it contains non-ASCII characters, it's already an emoji
  // eslint-disable-next-line no-control-regex
  if (/[^\x00-\x7F]/.test(trimmed)) return trimmed;
  // Otherwise look up the icon name
  return ICON_NAME_TO_EMOJI[trimmed.toLowerCase()] || null;
}

// Domain filter tabs
function DomainTabs({
  domains,
  selectedDomain,
  onSelectDomain
}: {
  domains: Domain[];
  selectedDomain: number | null;
  onSelectDomain: (domainId: number | null) => void;
}) {
  const { t } = useTranslation();
  return (
    <div className="flex flex-wrap gap-2 mb-6">
      <Button
        variant={selectedDomain === null ? 'default' : 'outline'}
        size="sm"
        onClick={() => onSelectDomain(null)}
        className={selectedDomain === null ? 'bg-teal-600 hover:bg-teal-700' : ''}
      >
        {t('leaderboard.all')}
      </Button>
      {domains.map(domain => (
        <Button
          key={domain.id}
          variant={selectedDomain === domain.id ? 'default' : 'outline'}
          size="sm"
          onClick={() => onSelectDomain(domain.id)}
          className={selectedDomain === domain.id ? 'bg-teal-600 hover:bg-teal-700' : ''}
        >
          {resolveIcon(domain.icon) && <span className="ms-1">{resolveIcon(domain.icon)}</span>}
          {domain.name}
        </Button>
      ))}
    </div>
  );
}

// Loading skeleton
function LoadingSkeleton() {
  return (
    <div className="container mx-auto px-4 py-8">
      <div className="animate-pulse">
        <div className="h-8 bg-gray-200 rounded w-48 mb-2" />
        <div className="h-4 bg-gray-200 rounded w-64 mb-8" />
        <div className="flex gap-2 mb-6">
          {[1, 2, 3, 4, 5].map(i => (
            <div key={i} className="h-8 bg-gray-200 rounded w-20" />
          ))}
        </div>
        <div className="h-24 bg-gray-200 rounded-xl mb-6" />
        <div className="space-y-3">
          {[1, 2, 3, 4, 5, 6, 7, 8].map(i => (
            <div key={i} className="h-16 bg-gray-200 rounded-lg" />
          ))}
        </div>
      </div>
    </div>
  );
}

// Empty state
function EmptyState() {
  const { t } = useTranslation();
  return (
    <div className="text-center py-16">
      <div className="w-20 h-20 bg-gray-100 dark:bg-gray-800 rounded-full flex items-center justify-center mx-auto mb-4">
        <span className="text-4xl">🏆</span>
      </div>
      <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">{t('leaderboard.noRankings')}</h3>
      <p className="text-gray-600 dark:text-gray-300 dark:text-gray-300">
        {t('leaderboard.startLearning')}
      </p>
    </div>
  );
}

// ─── Global Challenges Section ──────────────────────────────────────────────

function GlobalChallengesSection() {
  const { t } = useTranslation();
  const [tab, setTab] = useState<'active' | 'scheduled' | 'completed'>('active');

  const { data, isLoading } = useQuery({
    queryKey: ['globalChallenges', tab],
    queryFn: () => gamificationApi.fetchGlobalChallenges(tab),
    refetchInterval: tab === 'active' ? 30000 : undefined,
  });

  const challenges = data?.data?.results || data?.data || [];

  if (isLoading && challenges.length === 0) return null;

  return (
    <div className="mt-10 pt-8 border-t border-gray-200 dark:border-gray-700">
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-amber-400 to-orange-500 flex items-center justify-center">
            <Target className="w-5 h-5 text-white" />
          </div>
          <div>
            <h2 className="text-xl font-bold text-gray-900 dark:text-white">{t('leaderboard.globalChallenges')}</h2>
            <p className="text-sm text-gray-500 dark:text-gray-400">{t('leaderboard.competeRewards')}</p>
          </div>
        </div>

        {/* Tabs */}
        <div className="flex gap-1 p-1 bg-gray-100 dark:bg-gray-800 rounded-lg">
          {([['active', t('leaderboard.active')], ['scheduled', t('leaderboard.upcoming')], ['completed', t('leaderboard.finished')]] as ['active' | 'scheduled' | 'completed', string][]).map(([key, label]) => (
            <button
              key={key}
              onClick={() => setTab(key)}
              className={`px-3 py-1.5 rounded-md text-xs font-medium transition-all ${
                tab === key
                  ? 'bg-white dark:bg-gray-700 text-gray-900 dark:text-white shadow-sm'
                  : 'text-gray-600 dark:text-gray-400 hover:text-gray-900'
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {challenges.length === 0 ? (
        <div className="text-center py-8 text-gray-500 dark:text-gray-400">
          <p className="text-sm">
            {tab === 'active' && t('leaderboard.noActiveChallenges')}
            {tab === 'scheduled' && t('leaderboard.noUpcoming')}
            {tab === 'completed' && t('leaderboard.noCompleted')}
          </p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {challenges.map((challenge: any) => (
            <ChallengeCard key={challenge.id} challenge={challenge} />
          ))}
        </div>
      )}
    </div>
  );
}

function ChallengeCard({ challenge }: { challenge: any }) {
  const { t } = useTranslation();
  const timeRemaining = challenge.time_remaining;
  const days = timeRemaining ? Math.floor(timeRemaining / 86400) : 0;
  const hours = timeRemaining ? Math.floor((timeRemaining % 86400) / 3600) : 0;

  return (
    <Card className="overflow-hidden hover:shadow-lg transition-shadow">
      <div className="h-2" style={{ background: challenge.cover_color || '#0d9488' }} />
      <CardContent className="pt-4">
        <div className="flex items-start justify-between mb-3">
          <div className="flex items-center gap-2">
            <span className="text-2xl">{challenge.icon || '🏆'}</span>
            <div>
              <h3 className="font-semibold text-gray-900 dark:text-white text-sm">{challenge.title}</h3>
              <p className="text-xs text-gray-500 dark:text-gray-400 line-clamp-1">{challenge.description}</p>
            </div>
          </div>
          {challenge.featured && (
            <Badge className="bg-amber-100 text-amber-800 border-amber-200 text-xs shrink-0">
              <Flame className="w-3 h-3 me-1" /> {t('leaderboard.featured')}
            </Badge>
          )}
        </div>

        <div className="flex items-center gap-4 text-xs text-gray-600 dark:text-gray-400 mb-3">
          <span className="flex items-center gap-1">
            <Users className="w-3.5 h-3.5" /> {challenge.participants_count || 0} {t('leaderboard.joined')}
          </span>
          <span className="flex items-center gap-1">
            <Zap className="w-3.5 h-3.5 text-amber-500" /> {challenge.xp_reward} XP
          </span>
          {timeRemaining && (
            <span className="flex items-center gap-1">
              <Clock className="w-3.5 h-3.5" /> {days}d {hours}h {t('leaderboard.left')}
            </span>
          )}
        </div>

        {/* Progress bar */}
        {challenge.user_progress && (
          <div className="mb-3">
            <div className="flex justify-between text-xs mb-1">
              <span className="text-gray-600 dark:text-gray-400">{t('leaderboard.yourProgress')}</span>
              <span className="font-medium text-teal-600">{challenge.user_progress.progress}/{challenge.target_count}</span>
            </div>
            <div className="h-2 bg-gray-100 dark:bg-gray-700 rounded-full overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-teal-500 to-teal-400 rounded-full transition-all"
                style={{ width: `${challenge.user_progress.percentage}%` }}
              />
            </div>
          </div>
        )}

        {!challenge.user_joined && (
          <Button
            size="sm"
            className="w-full bg-teal-600 hover:bg-teal-700 text-white text-xs"
            onClick={() => gamificationApi.joinChallenge(challenge.id)}
          >
            {t('leaderboard.joinChallenge')}
          </Button>
        )}
        {challenge.user_joined && !challenge.user_progress?.status?.includes('completed') && (
          <Badge className="bg-teal-50 text-teal-700 border-teal-200 w-full justify-center py-1">
            {t('leaderboard.keepGoing')}
          </Badge>
        )}
        {challenge.user_progress?.status === 'completed' && (
          <Badge className="bg-green-50 text-green-700 border-green-200 w-full justify-center py-1">
            {t('leaderboard.completed')}
          </Badge>
        )}
      </CardContent>
    </Card>
  );
}

type Period = 'all_time' | 'daily' | 'weekly' | 'monthly';

const periodLabels: Record<Period, string> = {
  daily: 'Today',
  weekly: 'This Week',
  monthly: 'This Month',
  all_time: 'All Time',
};

export default function Leaderboard() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const [selectedDomain, setSelectedDomain] = useState<number | null>(null);
  const [selectedPeriod, setSelectedPeriod] = useState<Period>('all_time');
  const [displayCount, setDisplayCount] = useState(50);
  const [view, setView] = useState<'all' | 'nearby'>('all');
  const { user, isAuthenticated, isLoading: authLoading } = useAuth();

  if (authLoading) return (
    <div className="min-h-screen flex items-center justify-center">
      <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
    </div>
  );

  if (!isAuthenticated) {
    return <Navigate to="/login?redirect=/leaderboard" replace />;
  }

  // Fetch domains for filter tabs
  const { data: domainsData } = useQuery({
    queryKey: ['domains'],
    queryFn: () => domainsApi.fetchAll(),
  });

  // Fetch leaderboard — auto-refresh every 30s for live rankings
  const { data, isLoading, error } = useQuery({
    queryKey: ['leaderboard', selectedDomain, selectedPeriod],
    queryFn: () => gamificationApi.fetchLeaderboard(selectedDomain || undefined, 100, selectedPeriod),
    refetchInterval: 30000,
  });

  // "Around you": the endpoint answers 404 while its flag is off, and then the tab is hidden.
  const nearby = useQuery({
    queryKey: ['leaderboardNearby', selectedPeriod],
    queryFn: () => gamificationApi.fetchLeaderboardNearby(selectedPeriod),
    retry: false,
    refetchInterval: 30000,
  });
  const nearbyOff = (nearby.error as { response?: { status?: number } } | null)?.response?.status === 404;
  const showNearby = view === 'nearby' && !nearbyOff;

  if (isLoading) {
    return <LoadingSkeleton />;
  }

  if (error || !data?.data) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="text-center py-16">
          <p className="text-gray-500 dark:text-gray-400 dark:text-gray-400">{t('leaderboard.failedLoad')}</p>
        </div>
      </div>
    );
  }

  const { leaderboard, user_rank } = data.data;
  const domains = domainsData?.data || [];
  const displayedUsers = leaderboard.slice(0, displayCount);
  const hasMore = leaderboard.length > displayCount;

  if (leaderboard.length === 0) {
    return (
      <div className="container mx-auto px-4 py-8">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-2" dir={isAr ? 'rtl' : 'ltr'}>{t('leaderboard.heading')}</h1>
        <p className="text-gray-600 dark:text-gray-300 mb-8" dir={isAr ? 'rtl' : 'ltr'}>{t('leaderboard.subtitle')}</p>
        <EmptyState />
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO
        title={t('leaderboard.seoTitle', 'Leaderboard')}
        description={t('leaderboard.seoDescription', 'See top learners and compete with the community. Track your ranking and climb the leaderboard.')}
        url="/leaderboard"
      />
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white" dir={isAr ? 'rtl' : 'ltr'}>{t('leaderboard.heading')}</h1>
        <p className="text-gray-600 dark:text-gray-300" dir={isAr ? 'rtl' : 'ltr'}>{t('leaderboard.subtitle')}</p>
      </div>

      {/* Visibility switch: hides the learner from every board (P03 T18) */}
      <div className="mb-6 max-w-xl rounded-lg border border-gray-200 dark:border-gray-700 p-4">
        <LeaderboardOptOutSwitch />
      </div>

      {/* View: Everyone / Around you (hidden when the nearby endpoint is off) */}
      {!nearbyOff && (
        <div role="group" aria-label={t('leaderboard.viewLabel')} className="flex gap-1 mb-4 p-1 bg-gray-100 dark:bg-gray-800 rounded-lg w-fit">
          {([['all', t('leaderboard.viewEveryone')], ['nearby', t('leaderboard.viewNearby')]] as ['all' | 'nearby', string][]).map(([key, label]) => (
            <button
              key={key}
              type="button"
              aria-pressed={view === key}
              onClick={() => setView(key)}
              className={`px-4 py-2 min-h-11 rounded-md text-sm font-medium transition-all motion-reduce:transition-none ${
                view === key
                  ? 'bg-white dark:bg-gray-700 text-gray-900 dark:text-white shadow-sm'
                  : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white'
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      )}

      {/* Period Tabs */}
      <div className="flex gap-1 mb-6 p-1 bg-gray-100 dark:bg-gray-800 rounded-lg w-fit">
        {(Object.entries(periodLabels) as [Period, string][]).map(([key]) => (
          <button
            key={key}
            onClick={() => setSelectedPeriod(key)}
            className={`px-4 py-2 rounded-md text-sm font-medium transition-all ${
              selectedPeriod === key
                ? 'bg-white dark:bg-gray-700 text-gray-900 dark:text-white shadow-sm'
                : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white'
            }`}
          >
            {t(`leaderboard.period.${key}`)}
          </button>
        ))}
      </div>

      {/* Domain Filter Tabs */}
      {domains.length > 0 && !showNearby && (
        <DomainTabs
          domains={domains}
          selectedDomain={selectedDomain}
          onSelectDomain={setSelectedDomain}
        />
      )}

      {/* Hall of Fame — Top 3 */}
      {leaderboard.length >= 3 && !showNearby && (
        <div className="mb-8">
          <div className="grid grid-cols-3 gap-4 max-w-xl mx-auto">
            {/* 2nd place */}
            <div className="text-center pt-6">
              <div className="w-14 h-14 mx-auto rounded-full bg-gradient-to-br from-gray-300 to-gray-400 flex items-center justify-center text-white font-bold text-lg mb-2">
                {entryDisplayName(leaderboard[1]).charAt(0).toUpperCase()}
              </div>
              <p className="text-xs font-semibold text-gray-700 dark:text-gray-300 truncate">{entryDisplayName(leaderboard[1])}</p>
              <p className="text-xs text-amber-600 font-bold">{leaderboard[1].total_xp} XP</p>
              <span className="text-lg">🥈</span>
            </div>
            {/* 1st place */}
            <div className="text-center">
              <div className="w-16 h-16 mx-auto rounded-full bg-gradient-to-br from-amber-400 to-yellow-500 flex items-center justify-center text-white font-bold text-xl mb-2 ring-4 ring-amber-200">
                {entryDisplayName(leaderboard[0]).charAt(0).toUpperCase()}
              </div>
              <p className="text-sm font-bold text-gray-900 dark:text-white truncate">{entryDisplayName(leaderboard[0])}</p>
              <p className="text-sm text-amber-600 font-bold">{leaderboard[0].total_xp} XP</p>
              <span className="text-2xl">🥇</span>
            </div>
            {/* 3rd place */}
            <div className="text-center pt-8">
              <div className="w-12 h-12 mx-auto rounded-full bg-gradient-to-br from-orange-300 to-orange-500 flex items-center justify-center text-white font-bold mb-2">
                {entryDisplayName(leaderboard[2]).charAt(0).toUpperCase()}
              </div>
              <p className="text-xs font-semibold text-gray-700 dark:text-gray-300 truncate">{entryDisplayName(leaderboard[2])}</p>
              <p className="text-xs text-amber-600 font-bold">{leaderboard[2].total_xp} XP</p>
              <span className="text-lg">🥉</span>
            </div>
          </div>
        </div>
      )}

      {/* User's Rank Card */}
      {user_rank && user && !showNearby && (
        <div className="mb-6">
          <UserRankCard 
            rank={user_rank.rank}
            totalXp={user_rank.total_xp}
            currentLevel={user_rank.current_level}
            levelTitle={user_rank.level_title}
            username={user.first_name || `#${user_rank.rank}`}
          />
        </div>
      )}

      {/* Leaderboard List */}
      {showNearby && (
        nearby.data?.data
          ? <NearbyBoard data={nearby.data.data} />
          : nearby.isError
            ? <p role="alert" className="text-center py-12 text-gray-500 dark:text-gray-400">{t('leaderboard.nearbyFailed')}</p>
            : <div role="status" className="h-32 animate-pulse rounded-lg bg-gray-200 motion-reduce:animate-none" />
      )}
      {!showNearby && (
      <div className="leaderboard-table space-y-3" data-tour="leaderboard">
        {displayedUsers.map(entry => (
          <LeaderboardRow
            key={entry.rank}
            entry={entry}
            isCurrentUser={isSelfEntry(entry)}
          />
        ))}
      </div>
      )}

      {/* Load More Button */}
      {hasMore && !showNearby && (
        <div className="text-center mt-6">
          <Button 
            variant="outline"
            onClick={() => setDisplayCount(prev => prev + 50)}
          >
            {t('leaderboard.loadMore')}
          </Button>
        </div>
      )}

      {/* Global Challenges Section */}
      <GlobalChallengesSection />

      {/* Stats Footer */}
      <div className="mt-8 pt-6 border-t border-gray-200 dark:border-gray-700">
        <div className="flex justify-center gap-8 text-center">
          <div>
            <p className="text-2xl font-bold text-gray-900 dark:text-white">{leaderboard.length}</p>
            <p className="text-sm text-gray-500 dark:text-gray-400">{t('leaderboard.totalLearners')}</p>
          </div>
          <div>
            <p className="text-2xl font-bold text-amber-600">
              {leaderboard.reduce((sum: number, e: LeaderboardEntry) => sum + e.total_xp, 0).toLocaleString()}
            </p>
            <p className="text-sm text-gray-500 dark:text-gray-400">{t('leaderboard.totalXPEarned')}</p>
          </div>
          <div>
            <p className="text-2xl font-bold text-teal-600">
              {leaderboard.reduce((sum: number, e: LeaderboardEntry) => sum + (e.badges_count || 0), 0)}
            </p>
            <p className="text-sm text-gray-500 dark:text-gray-400">{t('leaderboard.badgesEarned')}</p>
          </div>
        </div>
      </div>
    </div>
  );
}