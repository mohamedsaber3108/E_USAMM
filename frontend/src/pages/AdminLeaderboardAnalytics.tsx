import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton, AdminStatCard } from '@/components/admin/AdminShared';
import SEO from '@/components/SEO';
import { adminApi } from '@/api/admin';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Bdi } from '@/components/ui/Bdi';
import { fmtNumber } from '@/lib/formatAdmin';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Loader2,
  Trophy,
  TrendingUp,
  Users,
  Zap,
  Award,
  BarChart3,
} from 'lucide-react';

interface XPBucket {
  range: string;
  count: number;
}

interface TopMover {
  user_id: number;
  email: string;
  full_name: string;
  xp_gained: number;
  current_level: number;
}

interface EngagementSummary {
  total_active_users: number;
  total_xp_awarded: number;
  total_transactions: number;
  total_badges_earned: number;
  avg_xp_per_user: number;
}

interface XPSource {
  source: string;
  total: number;
  count: number;
}

interface LeaderboardAnalytics {
  period: string;
  xp_distribution: XPBucket[];
  top_movers: TopMover[];
  engagement: EngagementSummary;
  xp_by_source: XPSource[];
}

/**
 * The API sends `summary`, an `xp_distribution` object ({"1-100": n}) and movers with
 * `name`/`level`. Map that to what the page draws and default every missing part.
 */
export function normalizeAnalytics(raw: unknown): LeaderboardAnalytics {
  const r = (raw ?? {}) as Record<string, unknown>;
  const s = (r.summary ?? r.engagement ?? {}) as Partial<EngagementSummary>;
  const dist = r.xp_distribution;
  const buckets: XPBucket[] = Array.isArray(dist)
    ? (dist as XPBucket[])
    : Object.entries((dist ?? {}) as Record<string, number>).map(([range, count]) => ({ range, count: Number(count) || 0 }));
  const movers = (Array.isArray(r.top_movers) ? r.top_movers : []) as Record<string, unknown>[];
  return {
    period: String(r.period ?? ''),
    xp_distribution: buckets,
    top_movers: movers.map((m) => ({
      user_id: Number(m.user_id),
      email: String(m.email ?? m.username ?? ''),
      full_name: String(m.full_name ?? m.name ?? ''),
      xp_gained: Number(m.xp_gained) || 0,
      current_level: Number(m.current_level ?? m.level) || 1,
    })),
    engagement: {
      total_active_users: s.total_active_users ?? 0,
      total_xp_awarded: s.total_xp_awarded ?? 0,
      total_transactions: s.total_transactions ?? 0,
      total_badges_earned: s.total_badges_earned ?? 0,
      avg_xp_per_user: s.avg_xp_per_user ?? 0,
    },
    xp_by_source: (Array.isArray(r.xp_by_source) ? (r.xp_by_source as XPSource[]) : []).map((x) => ({
      source: String(x.source ?? ''),
      total: Number(x.total) || 0,
      count: Number(x.count) || 0,
    })),
  };
}

export default function AdminLeaderboardAnalytics() {
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();
  const { isLoading: authLoading, isAdmin } = useAdminGuard();
  const lang = i18n.language;
  const xp = (n: number) => t('adminLeaderboardAnalytics.xpAmount', { count: fmtNumber(n, lang) });

  const [period, setPeriod] = useState('monthly');

  const { data, isLoading } = useQuery<LeaderboardAnalytics>({
    queryKey: ['admin-leaderboard-analytics', period],
    queryFn: async () => {
      const res = await adminApi.leaderboardAnalytics<unknown>(period);
      return normalizeAnalytics(res.data);
    },
    enabled: !!isAdmin,
  });

  if (authLoading) return <AdminLoadingSkeleton statCards={4} />;

  if (!isAdmin) {
    navigate('/');
    return null;
  }

  const maxBucket = data ? Math.max(...data.xp_distribution.map(b => b.count), 1) : 1;
  const maxSource = data ? Math.max(...data.xp_by_source.map(s => s.total), 1) : 1;

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO
        title={t('adminLeaderboardAnalytics.title')}
        description={t('adminLeaderboardAnalytics.seoDescription')}
        url="/admin/leaderboard-analytics"
      />

      <AdminPageHeader
        icon={Trophy}
        iconColor="text-amber-500"
        title={t('adminLeaderboardAnalytics.title')}
        subtitle={t('adminLeaderboardAnalytics.subtitle')}
        actions={
          <Select value={period} onValueChange={setPeriod}>
            <SelectTrigger className="w-40" aria-label={t('adminLeaderboardAnalytics.periodLabel')}>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="daily">{t('adminLeaderboardAnalytics.period.daily')}</SelectItem>
              <SelectItem value="weekly">{t('adminLeaderboardAnalytics.period.weekly')}</SelectItem>
              <SelectItem value="monthly">{t('adminLeaderboardAnalytics.period.monthly')}</SelectItem>
            </SelectContent>
          </Select>
        }
      />

      {isLoading ? (
        <div className="flex justify-center py-20">
          <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
        </div>
      ) : data ? (
        <div className="space-y-6">
          {/* Engagement Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <AdminStatCard title={t('adminLeaderboardAnalytics.stats.activeUsers')} value={fmtNumber(data.engagement.total_active_users, lang)} icon={Users} color="text-blue-600 bg-blue-50 dark:bg-blue-900/30 dark:text-blue-400" />
            <AdminStatCard title={t('adminLeaderboardAnalytics.stats.totalXp')} value={fmtNumber(data.engagement.total_xp_awarded, lang)} icon={Zap} color="text-amber-600 bg-amber-50 dark:bg-amber-900/30 dark:text-amber-400" />
            <AdminStatCard title={t('adminLeaderboardAnalytics.stats.badges')} value={fmtNumber(data.engagement.total_badges_earned, lang)} icon={Award} color="text-purple-600 bg-purple-50 dark:bg-purple-900/30 dark:text-purple-400" />
            <AdminStatCard title={t('adminLeaderboardAnalytics.stats.avgXp')} value={fmtNumber(Math.round(data.engagement.avg_xp_per_user), lang)} icon={BarChart3} color="text-green-600 bg-green-50 dark:bg-green-900/30 dark:text-green-400" />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* XP Distribution */}
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.2 }}>
              <Card>
                <CardHeader>
                  <CardTitle className="text-base flex items-center gap-2">
                    <BarChart3 className="w-5 h-5 text-indigo-500" />
                    {t('adminLeaderboardAnalytics.distribution')}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    {data.xp_distribution.map((bucket, i) => (
                      <div key={i} className="flex items-center gap-3">
                        <span className="text-xs text-gray-500 dark:text-gray-400 w-20 shrink-0"><Bdi dir="ltr">{bucket.range}</Bdi></span>
                        <div className="flex-1 bg-gray-100 dark:bg-gray-800 rounded-full h-5 overflow-hidden">
                          <div
                            className="bg-indigo-500 h-full rounded-full transition-all"
                            style={{ width: `${(bucket.count / maxBucket) * 100}%` }}
                          />
                        </div>
                        <span className="text-xs font-medium text-gray-700 dark:text-gray-300 w-8 text-end">
                          <Bdi>{fmtNumber(bucket.count, lang)}</Bdi>
                        </span>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </motion.div>

            {/* Top Movers */}
            <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.3 }}>
              <Card>
                <CardHeader>
                  <CardTitle className="text-base flex items-center gap-2">
                    <TrendingUp className="w-5 h-5 text-green-500" />
                    {t('adminLeaderboardAnalytics.topMovers')}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  {data.top_movers.length === 0 ? (
                    <p className="text-sm text-gray-400 text-center py-8">
                      {t('adminLeaderboardAnalytics.noActivity')}
                    </p>
                  ) : (
                    <div className="space-y-3">
                      {data.top_movers.map((mover, i) => (
                        <div key={mover.user_id} className="flex items-center gap-3">
                          <span className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold ${
                            i === 0 ? 'bg-amber-100 text-amber-700' :
                            i === 1 ? 'bg-gray-100 text-gray-600' :
                            i === 2 ? 'bg-orange-100 text-orange-700' :
                            'bg-gray-50 text-gray-500 dark:bg-gray-800 dark:text-gray-400'
                          }`}>
                            <Bdi>{fmtNumber(i + 1, lang)}</Bdi>
                          </span>
                          <div className="flex-1 min-w-0">
                            <p className="text-sm font-medium text-gray-900 dark:text-white truncate">
                              <Bdi>{mover.full_name || mover.email}</Bdi>
                            </p>
                            <p className="text-xs text-gray-400">
                              {t('adminLeaderboardAnalytics.level', { level: fmtNumber(mover.current_level, lang) })}
                            </p>
                          </div>
                          <Badge className="bg-green-100 text-green-700 border-green-200 text-xs">
                            <Bdi>{`+${xp(mover.xp_gained)}`}</Bdi>
                          </Badge>
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            </motion.div>
          </div>

          {/* XP by Source */}
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.4 }}>
            <Card>
              <CardHeader>
                <CardTitle className="text-base flex items-center gap-2">
                  <Zap className="w-5 h-5 text-amber-500" />
                  {t('adminLeaderboardAnalytics.bySource')}
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {data.xp_by_source.map((source, i) => (
                    <div key={i} className="flex items-center gap-3">
                      <span className="text-xs text-gray-500 dark:text-gray-400 w-32 shrink-0 truncate" title={source.source}>
                        <Bdi dir="ltr">{source.source}</Bdi>
                      </span>
                      <div className="flex-1 bg-gray-100 dark:bg-gray-800 rounded-full h-5 overflow-hidden">
                        <div
                          className="bg-amber-500 h-full rounded-full transition-all"
                          style={{ width: `${(source.total / maxSource) * 100}%` }}
                        />
                      </div>
                      <span className="text-xs font-medium text-gray-700 dark:text-gray-300 w-20 text-end">
                        <Bdi>{xp(source.total)}</Bdi>
                      </span>
                      <span className="text-xs text-gray-400 w-12 text-end">
                        <Bdi dir="ltr">{`(${fmtNumber(source.count, lang)})`}</Bdi>
                      </span>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </motion.div>
        </div>
      ) : (
        <Card>
          <CardContent className="py-16 text-center">
            <Trophy className="w-12 h-12 text-gray-300 dark:text-gray-600 mx-auto mb-4" />
            <p className="text-gray-500 dark:text-gray-400">
              {t('adminLeaderboardAnalytics.loadFailed')}
            </p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
