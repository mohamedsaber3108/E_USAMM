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
import { fmtDate, fmtNumber } from '@/lib/formatAdmin';
import {
  Bell,
  Mail,
  Send,
  Search,
  ArrowLeft,
  Loader2,
  ShieldOff,
  Megaphone,
  MailCheck,
  MailX,
  Eye,
  CheckCircle,
  XCircle,
} from 'lucide-react';

// Types
interface NotificationItem {
  id: number;
  notif_type: string;
  title: string;
  body?: string;
  is_read: boolean;
  created_at: string;
}

interface EmailLogItem {
  id: number;
  email_type: string;
  subject: string;
  recipient_email: string;
  status: string;
  sent_at: string | null;
  error_message: string;
  created_at: string;
}

interface NotificationStats {
  total: number;
  unread: number;
  by_type: Record<string, number>;
  emails_sent: number;
  emails_failed: number;
}

const NOTIF_TYPE_COLORS: Record<string, string> = {
  course: 'bg-blue-100 text-blue-700 border-blue-200',
  achievement: 'bg-amber-100 text-amber-700 border-amber-200',
  reminder: 'bg-purple-100 text-purple-700 border-purple-200',
  system: 'bg-gray-100 text-gray-700 border-gray-200',
  social: 'bg-pink-100 text-pink-700 border-pink-200',
  streak: 'bg-orange-100 text-orange-700 border-orange-200',
  promotion: 'bg-green-100 text-green-700 border-green-200',
};

const EMAIL_STATUS_COLORS: Record<string, string> = {
  pending: 'bg-gray-100 text-gray-700 border-gray-200',
  sent: 'bg-blue-100 text-blue-700 border-blue-200',
  delivered: 'bg-green-100 text-green-700 border-green-200',
  opened: 'bg-emerald-100 text-emerald-700 border-emerald-200',
  clicked: 'bg-teal-100 text-teal-700 border-teal-200',
  bounced: 'bg-amber-100 text-amber-700 border-amber-200',
  failed: 'bg-red-100 text-red-700 border-red-200',
};

// Values only; labels come from t() in the component.
const NOTIF_TYPE_OPTIONS = ['system', 'course', 'achievement', 'reminder', 'promotion', 'streak'];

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

export default function AdminNotifications() {
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();
  const { user, isLoading: authLoading } = useAuth();
  const queryClient = useQueryClient();
  const lang = i18n.language;
  const isAdmin = user?.is_staff === true;

  const [typeFilter, setTypeFilter] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [emailStatusFilter, setEmailStatusFilter] = useState('all');
  const [emailSearch, setEmailSearch] = useState('');
  const [showBroadcast, setShowBroadcast] = useState(false);
  const [broadcastTitle, setBroadcastTitle] = useState('');
  const [broadcastBody, setBroadcastBody] = useState('');
  const [broadcastUrl, setBroadcastUrl] = useState('');

  // Static t() calls on purpose, so the key test and the gate can see every key.
  const typeLabel = (value: string) => {
    if (value === 'system') return t('adminNotifications.types.system');
    if (value === 'course') return t('adminNotifications.types.course');
    if (value === 'achievement') return t('adminNotifications.types.achievement');
    if (value === 'reminder') return t('adminNotifications.types.reminder');
    if (value === 'promotion') return t('adminNotifications.types.promotion');
    if (value === 'streak') return t('adminNotifications.types.streak');
    if (value === 'social') return t('adminNotifications.types.social');
    return value;
  };
  const emailStatusLabel = (value: string) => {
    if (value === 'pending') return t('adminNotifications.emailStatus.pending');
    if (value === 'sent') return t('adminNotifications.emailStatus.sent');
    if (value === 'delivered') return t('adminNotifications.emailStatus.delivered');
    if (value === 'opened') return t('adminNotifications.emailStatus.opened');
    if (value === 'clicked') return t('adminNotifications.emailStatus.clicked');
    if (value === 'bounced') return t('adminNotifications.emailStatus.bounced');
    if (value === 'failed') return t('adminNotifications.emailStatus.failed');
    return value;
  };

  // Fetch stats
  const { data: stats } = useQuery<NotificationStats>({
    queryKey: ['admin-notification-stats'],
    queryFn: async () => {
      const res = await adminApi.notifications.stats<NotificationStats>();
      return res.data;
    },
    enabled: !!isAdmin,
  });

  // Fetch notifications
  const { data: notifications = [], isLoading: notifsLoading } = useQuery<NotificationItem[]>({
    queryKey: ['admin-notifications', typeFilter, searchQuery],
    queryFn: async () => {
      const res = await adminApi.notifications.list<unknown>({
        notif_type: typeFilter !== 'all' ? typeFilter : undefined,
        search: searchQuery || undefined,
      });
      return listData<NotificationItem>(res.data);
    },
    enabled: !!isAdmin,
  });

  // Fetch email logs
  const { data: emailLogs = [], isLoading: logsLoading } = useQuery<EmailLogItem[]>({
    queryKey: ['admin-email-logs', emailStatusFilter, emailSearch],
    queryFn: async () => {
      const res = await adminApi.notifications.emailLogs<unknown>({
        status: emailStatusFilter !== 'all' ? emailStatusFilter : undefined,
        search: emailSearch || undefined,
      });
      return listData<EmailLogItem>(res.data);
    },
    enabled: !!isAdmin,
  });

  // Broadcast mutation
  const broadcastMutation = useMutation({
    mutationFn: async (data: { title: string; body: string; action_url: string }) => {
      const res = await adminApi.notifications.broadcast(data);
      return res.data;
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ['admin-notifications'] });
      queryClient.invalidateQueries({ queryKey: ['admin-notification-stats'] });
      toast.success(t('adminNotifications.toast.broadcastSent', { count: fmtNumber(data.created, lang) }));
      setShowBroadcast(false);
      setBroadcastTitle('');
      setBroadcastBody('');
      setBroadcastUrl('');
    },
    onError: () => {
      toast.error(t('adminNotifications.toast.broadcastFailed'));
    },
  });

  // Delete notification mutation
  const deleteMutation = useMutation({
    mutationFn: async (id: number) => {
      await adminApi.notifications.delete(id);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-notifications'] });
      queryClient.invalidateQueries({ queryKey: ['admin-notification-stats'] });
      toast.success(t('adminNotifications.toast.deleted'));
    },
    onError: () => {
      toast.error(t('adminNotifications.toast.deleteFailed'));
    },
  });

  if (authLoading) return <LoadingSkeleton />;
  if (!isAdmin) {
    return (
      <div className="container mx-auto px-4 py-16 text-center">
        <ShieldOff className="w-16 h-16 text-red-400 mx-auto mb-4" />
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
          {t('adminNotifications.unauthorized')}
        </h1>
        <p className="text-gray-500">{t('adminNotifications.unauthorizedBody')}</p>
      </div>
    );
  }

  const thClass = 'text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400';

  return (
    <>
      <SEO title={t('adminNotifications.title')} />
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="flex items-center gap-4 mb-6">
          <button
            onClick={() => navigate('/admin')}
            aria-label={t('adminNotifications.back')}
            className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
          >
            <DirIcon><ArrowLeft className="w-5 h-5" /></DirIcon>
          </button>
          <div className="flex-1">
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
              {t('adminNotifications.title')}
            </h1>
            <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
              {t('adminNotifications.subtitle')}
            </p>
          </div>
          <button
            onClick={() => setShowBroadcast(true)}
            className="inline-flex items-center gap-2 px-4 py-2 bg-teal-700 text-white rounded-lg hover:bg-teal-800 text-sm font-medium"
          >
            <Megaphone className="w-4 h-4" />
            {t('adminNotifications.broadcast')}
          </button>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          <StatCard
            title={t('adminNotifications.stats.total')}
            value={fmtNumber(stats?.total ?? 0, lang)}
            icon={Bell}
            color="bg-blue-50 text-blue-600 dark:bg-blue-900/30 dark:text-blue-400"
          />
          <StatCard
            title={t('adminNotifications.stats.unread')}
            value={fmtNumber(stats?.unread ?? 0, lang)}
            icon={Eye}
            color="bg-amber-50 text-amber-600 dark:bg-amber-900/30 dark:text-amber-400"
          />
          <StatCard
            title={t('adminNotifications.stats.emailsSent')}
            value={fmtNumber(stats?.emails_sent ?? 0, lang)}
            icon={MailCheck}
            color="bg-green-50 text-green-600 dark:bg-green-900/30 dark:text-green-400"
          />
          <StatCard
            title={t('adminNotifications.stats.emailsFailed')}
            value={fmtNumber(stats?.emails_failed ?? 0, lang)}
            icon={MailX}
            color="bg-red-50 text-red-600 dark:bg-red-900/30 dark:text-red-400"
          />
        </div>

        {/* Tabs */}
        <Tabs defaultValue="notifications" className="space-y-6">
          <TabsList>
            <TabsTrigger value="notifications">
              <Bell className="w-4 h-4 me-2" />
              {t('adminNotifications.tabs.notifications')}
            </TabsTrigger>
            <TabsTrigger value="emails">
              <Mail className="w-4 h-4 me-2" />
              {t('adminNotifications.tabs.emails')}
            </TabsTrigger>
          </TabsList>

          {/* === Notifications Tab === */}
          <TabsContent value="notifications">
            <Card>
              <CardHeader>
                <div className="flex flex-col sm:flex-row justify-between gap-4">
                  <CardTitle className="text-lg">
                    {t('adminNotifications.list.title')}
                  </CardTitle>
                  <div className="flex gap-2 flex-wrap">
                    <div className="relative">
                      <Search className="absolute start-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                      <input
                        type="text"
                        dir="auto"
                        placeholder={t('adminNotifications.search')}
                        aria-label={t('adminNotifications.searchLabel')}
                        value={searchQuery}
                        onChange={e => setSearchQuery(e.target.value)}
                        className="ps-9 pe-3 py-2 border rounded-lg text-sm bg-white dark:bg-gray-800 dark:border-gray-600 w-48"
                      />
                    </div>
                    <select
                      value={typeFilter}
                      aria-label={t('adminNotifications.list.typeFilter')}
                      onChange={e => setTypeFilter(e.target.value)}
                      className="border rounded-lg px-3 py-2 text-sm bg-white dark:bg-gray-800 dark:border-gray-600"
                    >
                      <option value="all">{t('adminNotifications.list.allTypes')}</option>
                      {NOTIF_TYPE_OPTIONS.map(value => (
                        <option key={value} value={value}>
                          {typeLabel(value)}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                {notifsLoading ? (
                  <div className="flex justify-center py-12">
                    <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
                  </div>
                ) : notifications.length === 0 ? (
                  <EmptyState
                    message={t('adminNotifications.list.empty')}
                    icon={Bell}
                  />
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b dark:border-gray-700">
                          <th className={thClass}>{t('adminNotifications.cols.type')}</th>
                          <th className={thClass}>{t('adminNotifications.cols.title')}</th>
                          <th className={thClass}>{t('adminNotifications.cols.read')}</th>
                          <th className={thClass}>{t('adminNotifications.cols.date')}</th>
                          <th className={thClass}>{t('adminNotifications.cols.actions')}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {notifications.map(notif => (
                          <motion.tr
                            key={notif.id}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            className="border-b dark:border-gray-700/50 hover:bg-gray-50 dark:hover:bg-gray-800/50"
                          >
                            <td className="py-3 px-2">
                              <Badge
                                variant="outline"
                                className={NOTIF_TYPE_COLORS[notif.notif_type] || 'bg-gray-100 text-gray-700'}
                              >
                                <Bdi>{typeLabel(notif.notif_type)}</Bdi>
                              </Badge>
                            </td>
                            <td className="py-3 px-2 max-w-[300px] truncate font-medium text-gray-900 dark:text-white">
                              <Bdi>{notif.title}</Bdi>
                            </td>
                            <td className="py-3 px-2">
                              {notif.is_read ? (
                                <CheckCircle
                                  className="w-4 h-4 text-green-500"
                                  role="img"
                                  aria-label={t('adminNotifications.read')}
                                />
                              ) : (
                                <XCircle
                                  className="w-4 h-4 text-gray-400"
                                  role="img"
                                  aria-label={t('adminNotifications.unread')}
                                />
                              )}
                            </td>
                            <td className="py-3 px-2 text-xs text-gray-500">
                              <Bdi>{fmtDate(notif.created_at, lang)}</Bdi>
                            </td>
                            <td className="py-3 px-2">
                              <button
                                onClick={() => deleteMutation.mutate(notif.id)}
                                disabled={deleteMutation.isPending}
                                className="text-red-600 hover:text-red-700 text-xs font-medium disabled:opacity-50"
                              >
                                {t('adminNotifications.delete')}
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

            {/* Type breakdown */}
            {stats?.by_type && Object.keys(stats.by_type).length > 0 && (
              <Card className="mt-4">
                <CardHeader>
                  <CardTitle className="text-lg">{t('adminNotifications.list.byType')}</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="flex flex-wrap gap-3">
                    {Object.entries(stats.by_type).map(([type, count]) => (
                      <div
                        key={type}
                        className="flex items-center gap-2 px-3 py-2 rounded-lg border dark:border-gray-700"
                      >
                        <Badge
                          variant="outline"
                          className={NOTIF_TYPE_COLORS[type] || 'bg-gray-100 text-gray-700'}
                        >
                          <Bdi>{typeLabel(type)}</Bdi>
                        </Badge>
                        <span className="font-bold text-gray-900 dark:text-white"><Bdi>{fmtNumber(count, lang)}</Bdi></span>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            )}
          </TabsContent>

          {/* === Email Logs Tab === */}
          <TabsContent value="emails">
            <Card>
              <CardHeader>
                <div className="flex flex-col sm:flex-row justify-between gap-4">
                  <CardTitle className="text-lg">
                    {t('adminNotifications.emails.title')}
                  </CardTitle>
                  <div className="flex gap-2 flex-wrap">
                    <div className="relative">
                      <Search className="absolute start-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                      <input
                        type="text"
                        dir="auto"
                        placeholder={t('adminNotifications.search')}
                        aria-label={t('adminNotifications.searchLabel')}
                        value={emailSearch}
                        onChange={e => setEmailSearch(e.target.value)}
                        className="ps-9 pe-3 py-2 border rounded-lg text-sm bg-white dark:bg-gray-800 dark:border-gray-600 w-48"
                      />
                    </div>
                    <select
                      value={emailStatusFilter}
                      aria-label={t('adminNotifications.emails.statusFilter')}
                      onChange={e => setEmailStatusFilter(e.target.value)}
                      className="border rounded-lg px-3 py-2 text-sm bg-white dark:bg-gray-800 dark:border-gray-600"
                    >
                      <option value="all">{t('adminNotifications.emails.allStatuses')}</option>
                      <option value="sent">{t('adminNotifications.emailStatus.sent')}</option>
                      <option value="delivered">{t('adminNotifications.emailStatus.delivered')}</option>
                      <option value="failed">{t('adminNotifications.emailStatus.failed')}</option>
                      <option value="bounced">{t('adminNotifications.emailStatus.bounced')}</option>
                      <option value="pending">{t('adminNotifications.emailStatus.pending')}</option>
                    </select>
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                {logsLoading ? (
                  <div className="flex justify-center py-12">
                    <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
                  </div>
                ) : emailLogs.length === 0 ? (
                  <EmptyState
                    message={t('adminNotifications.emails.empty')}
                    icon={Mail}
                  />
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b dark:border-gray-700">
                          <th className={thClass}>{t('adminNotifications.cols.type')}</th>
                          <th className={thClass}>{t('adminNotifications.cols.subject')}</th>
                          <th className={thClass}>{t('adminNotifications.cols.recipient')}</th>
                          <th className={thClass}>{t('adminNotifications.cols.status')}</th>
                          <th className={thClass}>{t('adminNotifications.cols.date')}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {emailLogs.map(log => (
                          <motion.tr
                            key={log.id}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            className="border-b dark:border-gray-700/50 hover:bg-gray-50 dark:hover:bg-gray-800/50"
                          >
                            <td className="py-3 px-2">
                              <Badge variant="outline" className="bg-gray-50 text-gray-600 border-gray-200 text-[10px]">
                                <Bdi dir="ltr">{log.email_type}</Bdi>
                              </Badge>
                            </td>
                            <td className="py-3 px-2 max-w-[250px] truncate font-medium text-gray-900 dark:text-white">
                              <Bdi>{log.subject}</Bdi>
                            </td>
                            <td className="py-3 px-2 text-xs text-gray-500">
                              <Bdi dir="ltr">{log.recipient_email}</Bdi>
                            </td>
                            <td className="py-3 px-2">
                              <Badge
                                variant="outline"
                                className={EMAIL_STATUS_COLORS[log.status] || 'bg-gray-100 text-gray-700'}
                              >
                                <Bdi>{emailStatusLabel(log.status)}</Bdi>
                              </Badge>
                            </td>
                            <td className="py-3 px-2 text-xs text-gray-500">
                              <Bdi>{fmtDate(log.created_at, lang)}</Bdi>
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
        </Tabs>

        {/* Broadcast Modal */}
        {showBroadcast && (
          <div className="fixed inset-0 z-[70] flex items-center justify-center bg-black/50">
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              className="bg-white dark:bg-gray-900 rounded-xl p-6 w-full max-w-md mx-4 shadow-xl"
            >
              <h3 className="text-lg font-bold text-gray-900 dark:text-white mb-4 flex items-center gap-2">
                <Megaphone className="w-5 h-5" />
                {t('adminNotifications.modal.title')}
              </h3>
              <div className="space-y-3">
                <input
                  type="text"
                  dir="auto"
                  value={broadcastTitle}
                  onChange={e => setBroadcastTitle(e.target.value)}
                  placeholder={t('adminNotifications.modal.titlePlaceholder')}
                  aria-label={t('adminNotifications.modal.titlePlaceholder')}
                  className="w-full border rounded-lg p-3 text-sm bg-white dark:bg-gray-800 dark:border-gray-600"
                />
                <textarea
                  dir="auto"
                  value={broadcastBody}
                  onChange={e => setBroadcastBody(e.target.value)}
                  placeholder={t('adminNotifications.modal.bodyPlaceholder')}
                  aria-label={t('adminNotifications.modal.bodyPlaceholder')}
                  className="w-full border rounded-lg p-3 text-sm bg-white dark:bg-gray-800 dark:border-gray-600 resize-none"
                  rows={3}
                />
                <input
                  type="text"
                  dir="auto"
                  value={broadcastUrl}
                  onChange={e => setBroadcastUrl(e.target.value)}
                  placeholder={t('adminNotifications.modal.urlPlaceholder')}
                  aria-label={t('adminNotifications.modal.urlPlaceholder')}
                  className="w-full border rounded-lg p-3 text-sm bg-white dark:bg-gray-800 dark:border-gray-600"
                />
              </div>
              <div className="flex gap-3 justify-end mt-4">
                <button
                  onClick={() => setShowBroadcast(false)}
                  className="px-4 py-2 text-sm rounded-lg border hover:bg-gray-50 dark:hover:bg-gray-800"
                >
                  {t('adminNotifications.modal.cancel')}
                </button>
                <button
                  onClick={() =>
                    broadcastMutation.mutate({
                      title: broadcastTitle,
                      body: broadcastBody,
                      action_url: broadcastUrl,
                    })
                  }
                  disabled={!broadcastTitle || !broadcastBody || broadcastMutation.isPending}
                  className="px-4 py-2 text-sm rounded-lg bg-teal-700 text-white hover:bg-teal-800 disabled:opacity-50 inline-flex items-center gap-2"
                >
                  {broadcastMutation.isPending && <Loader2 className="w-4 h-4 animate-spin" />}
                  <DirIcon><Send className="w-4 h-4" /></DirIcon>
                  {t('adminNotifications.modal.send')}
                </button>
              </div>
            </motion.div>
          </div>
        )}
      </div>
    </>
  );
}
