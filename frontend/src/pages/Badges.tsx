import { useQuery } from '@tanstack/react-query';
import QueryErrorState from '@/components/QueryErrorState';
import { useState } from 'react';
import { badgesApi, Badge, UserBadge, BadgeWithStatus } from '@/api';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import PartnerRewardsLink from '@/components/PartnerRewardsLink';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge as UIBadge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { SkeletonList, ListItemSkeleton } from '@/components/LoadingSkeletons';

// Rarity colors and styles
const rarityStyles: Record<string, { bg: string; border: string; text: string; glow: string }> = {
  common: { 
    bg: 'bg-gray-100', 
    border: 'border-gray-300', 
    text: 'text-gray-700',
    glow: ''
  },
  uncommon: { 
    bg: 'bg-green-50', 
    border: 'border-green-300', 
    text: 'text-green-700',
    glow: 'shadow-green-200'
  },
  rare: { 
    bg: 'bg-blue-50', 
    border: 'border-blue-300', 
    text: 'text-blue-700',
    glow: 'shadow-blue-200'
  },
  epic: { 
    bg: 'bg-purple-50', 
    border: 'border-purple-300', 
    text: 'text-purple-700',
    glow: 'shadow-purple-200'
  },
  legendary: { 
    bg: 'bg-amber-50', 
    border: 'border-amber-400', 
    text: 'text-amber-700',
    glow: 'shadow-lg shadow-amber-200 ring-2 ring-amber-300'
  },
};

// Badge type labels
const badgeTypeLabels: Record<string, string> = {
  achievement: 'Achievements',
  streak: 'Streak Badges',
  milestone: 'Milestones',
  special: 'Special Badges',
};

// Badge card component
function BadgeCard({ badge, isEarned, earnedAt }: { badge: Badge; isEarned: boolean; earnedAt?: string }) {
  const rarity = badge.rarity || 'common';
  const style = rarityStyles[rarity];
  
  return (
    <div 
      className={`relative rounded-xl border-2 p-4 transition-all duration-300 ${
        isEarned 
          ? `${style.bg} ${style.border} ${style.glow}` 
          : 'bg-gray-50 dark:bg-gray-900 border-gray-200 dark:border-gray-700 opacity-60'
      }`}
    >
      {/* Earned indicator */}
      {isEarned && (
        <div className="absolute top-2 end-2">
          <span className="text-green-500 text-lg">✓</span>
        </div>
      )}
      
      {/* Badge icon */}
      <div className={`text-5xl mb-3 ${isEarned ? '' : 'grayscale'}`}>
        {badge.icon}
      </div>
      
      {/* Badge info */}
      <h3 className={`font-semibold mb-1 ${isEarned ? style.text : 'text-gray-500'}`}>
        {badge.title}
      </h3>
      <p className="text-sm text-gray-600 dark:text-gray-300 mb-2 line-clamp-2">
        {badge.description}
      </p>
      
      {/* XP reward */}
      <div className="flex items-center justify-between">
        <UIBadge variant="outline" className="text-xs">
          +{badge.xp_reward} XP
        </UIBadge>
        {badge.rarity && badge.rarity !== 'common' && (
          <span className={`text-xs font-medium ${style.text}`}>
            {badge.rarity.charAt(0).toUpperCase() + badge.rarity.slice(1)}
          </span>
        )}
      </div>
      
      {/* Earned date */}
      {isEarned && earnedAt && (
        <p className="text-xs text-gray-500 dark:text-gray-400 mt-2">
          Earned: {new Date(earnedAt).toLocaleDateString()}
        </p>
      )}
      
      {/* Locked overlay */}
      {!isEarned && (
        <div className="absolute inset-0 flex items-center justify-center bg-gray-100/50 rounded-xl">
          <span className="text-2xl">🔒</span>
        </div>
      )}
    </div>
  );
}

// Stats card component
function StatsCard({ title, value, icon }: { title: string; value: number | string; icon: string }) {
  return (
    <Card>
      <CardContent className="pt-6 text-center">
        <div className="text-3xl mb-2">{icon}</div>
        <p className="text-2xl font-bold text-gray-900 dark:text-white dark:text-white">{value}</p>
        <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-400">{title}</p>
      </CardContent>
    </Card>
  );
}

// Filter tabs component
function FilterTabs({ 
  selectedType, 
  onSelectType 
}: { 
  selectedType: string | null;
  onSelectType: (type: string | null) => void;
}) {
  const { t } = useTranslation();
  const types = [
    { value: null, label: t('badges.filter.all') },
    { value: 'achievement', label: t('badges.filter.achievements') },
    { value: 'streak', label: t('badges.filter.streaks') },
    { value: 'milestone', label: t('badges.filter.milestones') },
    { value: 'special', label: t('badges.filter.special') },
  ];
  
  return (
    <div className="flex flex-wrap gap-2 mb-6">
      {types.map(type => (
        <Button
          key={type.value || 'all'}
          variant={selectedType === type.value ? 'default' : 'outline'}
          size="sm"
          onClick={() => onSelectType(type.value)}
          className={selectedType === type.value ? 'bg-teal-600 hover:bg-teal-700' : ''}
        >
          {type.label}
        </Button>
      ))}
    </div>
  );
}

// Loading skeleton
function LoadingSkeleton() {
  return (
    <div className="container mx-auto px-4 py-8">
      <div className="animate-pulse mb-8">
        <div className="h-8 bg-gray-200 dark:bg-gray-700 rounded w-48 mb-2" />
        <div className="h-4 bg-gray-200 dark:bg-gray-700 rounded w-64 mb-8" />
      </div>
      <SkeletonList count={8} ItemComponent={ListItemSkeleton} />
    </div>
  );
}

export default function Badges() {
  const { t, i18n } = useTranslation();
  const isAr = i18n.language === 'ar';
  const [selectedType, setSelectedType] = useState<string | null>(null);
  
  // Fetch all badges
  const { data: badgesData, isLoading: badgesLoading, isError: badgesError, refetch: refetchBadges } = useQuery({
    queryKey: ['badges', selectedType],
    queryFn: () => badgesApi.fetchAll(selectedType || undefined),
  });
  
  // Fetch user's earned badges
  const { data: myBadgesData } = useQuery({
    queryKey: ['my-badges'],
    queryFn: () => badgesApi.fetchMyBadges(),
  });
  
  if (badgesLoading) {
    return <LoadingSkeleton />;
  }
  if (badgesError && !badgesData) {
    return <QueryErrorState onRetry={refetchBadges} testId="badges-error" />;
  }

  // Safely extract badges - handle both array and paginated response
  const allBadgesRaw = badgesData?.data;
  const myBadgesRaw = myBadgesData?.data;

  const allBadges: Badge[] = Array.isArray(allBadgesRaw) ? allBadgesRaw : (allBadgesRaw as any)?.results || [];
  const myBadges: UserBadge[] = Array.isArray(myBadgesRaw) ? myBadgesRaw : (myBadgesRaw as any)?.results || [];

  // Create a map of earned badges for quick lookup
  const earnedBadgeIds = new Set(myBadges.map(ub => ub.badge.id));
  const earnedBadgeMap = new Map(myBadges.map(ub => [ub.badge.id, ub.earned_at]));
  
  // Combine badges with earned status
  const badgesWithStatus: BadgeWithStatus[] = allBadges.map(badge => ({
    ...badge,
    earned: earnedBadgeIds.has(badge.id),
    earned_at: earnedBadgeMap.get(badge.id),
  }));
  
  // Calculate stats
  const totalBadges = allBadges.length;
  const earnedCount = badgesWithStatus.filter(b => b.earned).length;
  const totalXpFromBadges = myBadges.reduce((sum, ub) => sum + ub.badge.xp_reward, 0);
  const progressPercentage = totalBadges > 0 ? Math.round((earnedCount / totalBadges) * 100) : 0;
  
  // Group badges by type for display
  const groupedBadges = badgesWithStatus.reduce((acc, badge) => {
    const type = badge.badge_type;
    if (!acc[type]) acc[type] = [];
    acc[type].push(badge);
    return acc;
  }, {} as Record<string, BadgeWithStatus[]>);
  
  return (
    <div className="container mx-auto px-4 py-8">
      <SEO
        title={t('badges.seoTitle', 'My Badges')}
        description={t('badges.seoDescription', 'Track your achievements and unlock new badges as you progress through your learning journey.')}
        url="/badges"
      />
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white dark:text-white" dir={isAr ? 'rtl' : 'ltr'}>{t('badges.heading')}</h1>
        <p className="text-gray-600 dark:text-gray-300 dark:text-gray-300" dir={isAr ? 'rtl' : 'ltr'}>{t('badges.subtitle')}</p>
        <PartnerRewardsLink />
      </div>
      
      {/* Stats Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
        <StatsCard
          icon="🏅"
          title={t('badges.badgesEarned')}
          value={`${earnedCount}/${totalBadges}`}
        />
        <StatsCard
          icon="⭐"
          title={t('badges.xpFromBadges')}
          value={totalXpFromBadges.toLocaleString()}
        />
        <StatsCard
          icon="📊"
          title={t('badges.completion')}
          value={`${progressPercentage}%`}
        />
        <StatsCard
          icon="🔥"
          title={t('badges.currentStreak')}
          value="—"
        />
      </div>
      
      {/* Progress Bar */}
      <Card className="mb-8">
        <CardContent className="pt-6">
          <div className="flex justify-between text-sm mb-2">
            <span className="font-medium text-gray-700 dark:text-gray-200 dark:text-gray-200">{t('badges.overallProgress')}</span>
            <span className="font-bold text-teal-600">{progressPercentage}%</span>
          </div>
          <div className="h-3 bg-gray-200 rounded-full overflow-hidden">
            <div 
              className="h-full bg-gradient-to-r from-teal-500 to-blue-500 rounded-full transition-all duration-500"
              style={{ width: `${progressPercentage}%` }}
            />
          </div>
          <p className="text-xs text-gray-500 dark:text-gray-400 mt-2">
            {t('badges.badgesEarnedOf', { earned: earnedCount, total: totalBadges })}
          </p>
        </CardContent>
      </Card>
      
      {/* Filter Tabs */}
      <FilterTabs 
        selectedType={selectedType}
        onSelectType={setSelectedType}
      />
      
      {/* Badges Grid - Grouped by Type */}
      {selectedType === null ? (
        // Show all badges grouped by type
        <div className="space-y-8">
          {Object.entries(groupedBadges).map(([type, badges]) => (
            <div key={type}>
              <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-4">
                {badgeTypeLabels[type] || type}
                <span className="text-sm font-normal text-gray-500 dark:text-gray-400 ms-2">
                  ({badges.filter(b => b.earned).length}/{badges.length})
                </span>
              </h2>
              <div className="badges-collection grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4" data-tour="badges">
                {badges.map(badge => (
                  <BadgeCard
                    key={badge.id}
                    badge={badge}
                    isEarned={badge.earned}
                    earnedAt={badge.earned_at}
                  />
                ))}
              </div>
            </div>
          ))}
        </div>
      ) : (
        // Show filtered badges
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
          {badgesWithStatus.map(badge => (
            <BadgeCard 
              key={badge.id}
              badge={badge}
              isEarned={badge.earned}
              earnedAt={badge.earned_at}
            />
          ))}
        </div>
      )}
      
      {/* Empty State */}
      {allBadges.length === 0 && (
        <div className="text-center py-16">
          <div className="w-20 h-20 bg-gray-100 dark:bg-gray-800 rounded-full flex items-center justify-center mx-auto mb-4">
            <span className="text-4xl">🏆</span>
          </div>
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2" dir={isAr ? 'rtl' : 'ltr'}>{t('badges.noBadges')}</h3>
          <p className="text-gray-600 dark:text-gray-300 dark:text-gray-300" dir={isAr ? 'rtl' : 'ltr'}>
            {t('badges.startLearning')}
          </p>
        </div>
      )}
      
      {/* Recent Badges Section */}
      {myBadges.length > 0 && (
        <div className="mt-12">
          <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-4" dir={isAr ? 'rtl' : 'ltr'}>{t('badges.recentlyEarned')}</h2>
          <div className="flex flex-wrap gap-3">
            {myBadges.slice(0, 5).map(userBadge => (
              <div 
                key={userBadge.id}
                className="flex items-center gap-2 bg-teal-50 border border-teal-200 rounded-full px-4 py-2"
              >
                <span className="text-xl">{userBadge.badge.icon}</span>
                <span className="font-medium text-teal-700">{userBadge.badge.title}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}