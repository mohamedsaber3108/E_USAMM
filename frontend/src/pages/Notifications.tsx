import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { notificationsApi, Notification } from '@/api';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog';

// Notification type icons
const notificationIcons: Record<string, string> = {
  achievement: '🏆',
  course: '📚',
  streak: '🔥',
  reminder: '⏰',
  system: 'ℹ️',
  social: '👥',
};

// Notification type colors
const notificationColors: Record<string, string> = {
  achievement: 'border-amber-300 bg-amber-50',
  course: 'border-blue-300 bg-blue-50',
  streak: 'border-orange-300 bg-orange-50',
  reminder: 'border-purple-300 bg-purple-50',
  system: 'border-gray-300 bg-gray-50',
  social: 'border-green-300 bg-green-50',
};

// Relative time function
function timeAgo(dateString: string, t: (key: string) => string): string {
  const date = new Date(dateString);
  const now = new Date();
  const seconds = Math.floor((now.getTime() - date.getTime()) / 1000);

  if (seconds < 60) return t('notifications.justNow');
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes}${t('notifications.minutesAgo')}`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}${t('notifications.hoursAgo')}`;
  const days = Math.floor(hours / 24);
  if (days < 7) return `${days}${t('notifications.daysAgo')}`;
  const weeks = Math.floor(days / 7);
  if (weeks < 4) return `${weeks}${t('notifications.weeksAgo')}`;
  return date.toLocaleDateString();
}

// Filter tabs component
function FilterTabs({
  selectedFilter,
  onSelectFilter,
  unreadCount,
  t
}: {
  selectedFilter: string | null;
  onSelectFilter: (filter: string | null) => void;
  unreadCount: number;
  t: (key: string) => string;
}) {
  const filters = [
    { value: null, label: t('notifications.filters.all') },
    { value: 'unread', label: t('notifications.filters.unread'), count: unreadCount },
    { value: 'achievement', label: t('notifications.filters.achievement') },
    { value: 'course', label: t('notifications.filters.course') },
    { value: 'streak', label: t('notifications.filters.streak') },
    { value: 'system', label: t('notifications.filters.system') },
  ];
  
  return (
    <div className="flex flex-wrap gap-2 mb-6">
      {filters.map(filter => (
        <Button
          key={filter.value || 'all'}
          variant={selectedFilter === filter.value ? 'default' : 'outline'}
          size="sm"
          onClick={() => onSelectFilter(filter.value)}
          className={selectedFilter === filter.value ? 'bg-teal-600 hover:bg-teal-700' : ''}
        >
          {filter.label}
          {filter.count !== undefined && filter.count > 0 && (
            <Badge className="ms-2 bg-white dark:bg-gray-800 text-teal-700 text-xs">
              {filter.count}
            </Badge>
          )}
        </Button>
      ))}
    </div>
  );
}

// Notification card component
function NotificationCard({
  notification,
  onMarkRead,
  onDelete,
  isMarkingRead,
  isDeleting,
  t
}: {
  notification: Notification;
  onMarkRead: (read: boolean) => void;
  onDelete: () => void;
  isMarkingRead: boolean;
  isDeleting: boolean;
  t: (key: string) => string;
}) {
  const navigate = useNavigate();
  const typeColor = notificationColors[notification.notif_type] || notificationColors.system;
  const icon = notificationIcons[notification.notif_type] || 'ℹ️';
  
  const handleClick = () => {
    if (!notification.is_read) {
      onMarkRead(true);
    }
    if (notification.action_url) {
      navigate(notification.action_url);
    }
  };
  
  return (
    <div 
      className={`relative rounded-lg border-2 p-4 transition-all duration-200 ${
        notification.is_read 
          ? 'bg-white dark:bg-gray-800 border-gray-200' 
          : `${typeColor} cursor-pointer hover:shadow-md`
      }`}
      onClick={notification.action_url ? handleClick : undefined}
    >
      {/* Unread indicator */}
      {!notification.is_read && (
        <div className="absolute top-4 start-2 w-2 h-2 rounded-full bg-blue-500" />
      )}
      
      <div className="flex items-start gap-4">
        {/* Icon */}
        <div className={`text-2xl ${notification.is_read ? 'opacity-50' : ''}`}>
          {icon}
        </div>
        
        {/* Content */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <h3 className={`font-semibold ${notification.is_read ? 'text-gray-600' : 'text-gray-900'}`}>
              {notification.title}
            </h3>
            {!notification.is_read && (
              <Badge className="bg-blue-100 text-blue-800 text-xs">{t('notifications.new')}</Badge>
            )}
          </div>
          <p className={`text-sm mt-1 ${notification.is_read ? 'text-gray-500' : 'text-gray-700'}`}>
            {notification.body}
          </p>
          <p className="text-xs text-gray-400 mt-2">
            {timeAgo(notification.created_at, t)}
          </p>
          
          {/* Action button */}
          {notification.action_url && notification.action_text && (
            <Button 
              variant="link" 
              size="sm" 
              className="p-0 h-auto mt-2 text-teal-600"
              onClick={(e) => {
                e.stopPropagation();
                handleClick();
              }}
            >
              {notification.action_text} →
            </Button>
          )}
        </div>
        
        {/* Actions */}
        <div className="flex flex-col gap-2 shrink-0">
          <Button
            variant="ghost"
            size="sm"
            onClick={(e) => {
              e.stopPropagation();
              onMarkRead(!notification.is_read);
            }}
            disabled={isMarkingRead}
            className="text-xs"
          >
            {isMarkingRead ? '...' : notification.is_read ? t('notifications.markUnread') : t('notifications.markRead')}
          </Button>

          <AlertDialog>
            <AlertDialogTrigger asChild>
              <Button
                variant="ghost"
                size="sm"
                onClick={(e) => e.stopPropagation()}
                disabled={isDeleting}
                className="text-xs text-red-600 hover:text-red-700 hover:bg-red-50"
              >
                {isDeleting ? '...' : t('notifications.delete')}
              </Button>
            </AlertDialogTrigger>
            <AlertDialogContent onClick={(e) => e.stopPropagation()}>
              <AlertDialogHeader>
                <AlertDialogTitle>{t('notifications.deleteConfirm')}</AlertDialogTitle>
                <AlertDialogDescription>
                  {t('notifications.deleteDesc')}
                </AlertDialogDescription>
              </AlertDialogHeader>
              <AlertDialogFooter>
                <AlertDialogCancel>{t('notifications.cancel')}</AlertDialogCancel>
                <AlertDialogAction
                  onClick={(e) => {
                    e.stopPropagation();
                    onDelete();
                  }}
                  className="bg-red-600 hover:bg-red-700"
                >
                  {t('notifications.delete')}
                </AlertDialogAction>
              </AlertDialogFooter>
            </AlertDialogContent>
          </AlertDialog>
        </div>
      </div>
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
        <div className="space-y-3">
          {[1, 2, 3, 4, 5, 6].map(i => (
            <div key={i} className="h-24 bg-gray-200 rounded-lg" />
          ))}
        </div>
      </div>
    </div>
  );
}

// Empty state
function EmptyState({ filter, t }: { filter: string | null; t: (key: string) => string }) {
  return (
    <div className="text-center py-16">
      <div className="w-20 h-20 bg-gray-100 dark:bg-gray-800 rounded-full flex items-center justify-center mx-auto mb-4">
        <span className="text-4xl">
          {filter === 'unread' ? '📭' : '🎉'}
        </span>
      </div>
      <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">
        {filter === 'unread' ? t('notifications.emptyStates.noUnread') : t('notifications.emptyStates.allCaughtUp')}
      </h3>
      <p className="text-gray-600 dark:text-gray-300 dark:text-gray-300">
        {filter === 'unread'
          ? t('notifications.emptyStates.noUnreadDesc')
          : t('notifications.emptyStates.allCaughtUpDesc')}
      </p>
    </div>
  );
}

// SEO sits in a wrapper because the page returns early for loading and error.
export default function Notifications() {
  const { t } = useTranslation();
  return (
    <>
      <SEO title={t('seo5.notificationsTitle')} />
      <NotificationsList />
    </>
  );
}

function NotificationsList() {
  const { t } = useTranslation();
  const [selectedFilter, setSelectedFilter] = useState<string | null>(null);
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [markingReadId, setMarkingReadId] = useState<number | null>(null);
  const queryClient = useQueryClient();
  
  // Build query params
  const params: { notif_type?: string; is_read?: boolean } = {};
  if (selectedFilter && selectedFilter !== 'unread') {
    params.notif_type = selectedFilter;
  }
  if (selectedFilter === 'unread') {
    params.is_read = false;
  }
  
  // Fetch notifications
  const { data, isLoading, error } = useQuery({
    queryKey: ['notifications', params],
    queryFn: () => notificationsApi.fetchAll(params),
  });
  
  // Fetch unread count
  const { data: unreadData } = useQuery({
    queryKey: ['notifications', 'unread-count'],
    queryFn: () => notificationsApi.fetchUnreadCount(),
  });
  
  // Mark as read mutation
  const markReadMutation = useMutation({
    mutationFn: ({ id, read }: { id: number; read: boolean }) => {
      setMarkingReadId(id);
      return read 
        ? notificationsApi.markAsRead(id) 
        : notificationsApi.markAsUnread(id);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
      queryClient.invalidateQueries({ queryKey: ['notifications', 'unread-count'] });
      setMarkingReadId(null);
    },
    onError: () => {
      setMarkingReadId(null);
    },
  });
  
  // Mark all as read mutation
  const markAllReadMutation = useMutation({
    mutationFn: () => notificationsApi.markAllAsRead(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
      queryClient.invalidateQueries({ queryKey: ['notifications', 'unread-count'] });
    },
  });
  
  // Delete mutation
  const deleteMutation = useMutation({
    mutationFn: (id: number) => {
      setDeletingId(id);
      return notificationsApi.delete(id);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['notifications'] });
      queryClient.invalidateQueries({ queryKey: ['notifications', 'unread-count'] });
      setDeletingId(null);
    },
    onError: () => {
      setDeletingId(null);
    },
  });
  
  if (isLoading) {
    return <LoadingSkeleton />;
  }
  
  if (error) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="text-center py-16">
          <p className="text-gray-500 dark:text-gray-400 dark:text-gray-400">{t('notifications.failed')}</p>
        </div>
      </div>
    );
  }
  
  const notifications = data?.data?.results || [];
  const unreadCount = unreadData?.data?.unread_count || 0;
  
  return (
    <div className="container mx-auto px-4 py-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
        <div>
          <h1 className="text-3xl font-bold text-gray-900 dark:text-white dark:text-white">🔔 {t('notifications.title')}</h1>
          <p className="text-gray-600 dark:text-gray-300 dark:text-gray-300">
            {unreadCount > 0
              ? `${t('notifications.youHave')} ${unreadCount} ${unreadCount > 1 ? t('notifications.unreadPlural') : t('notifications.unread')}`
              : t('notifications.allCaughtUp')}
          </p>
        </div>

        {/* Actions */}
        {unreadCount > 0 && (
          <Button
            variant="outline"
            onClick={() => markAllReadMutation.mutate()}
            disabled={markAllReadMutation.isPending}
          >
            {markAllReadMutation.isPending ? t('notifications.markAllReading') : t('notifications.markAllRead')}
          </Button>
        )}
      </div>

      {/* Filter Tabs */}
      <FilterTabs
        selectedFilter={selectedFilter}
        onSelectFilter={setSelectedFilter}
        unreadCount={unreadCount}
        t={t}
      />
      
      {/* Notifications List */}
      {notifications.length > 0 ? (
        <div className="space-y-3">
          {notifications.map(notification => (
            <NotificationCard 
              key={notification.id}
              notification={notification}
              onMarkRead={(read) => markReadMutation.mutate({ id: notification.id, read })}
              onDelete={() => deleteMutation.mutate(notification.id)}
              isMarkingRead={markingReadId === notification.id}
              isDeleting={deletingId === notification.id}
              t={t}
            />
          ))}
        </div>
      ) : (
        <EmptyState filter={selectedFilter} t={t} />
      )}
      
      {/* Stats Footer */}
      {notifications.length > 0 && (
        <div className="mt-8 pt-6 border-t border-gray-200 dark:border-gray-700 dark:border-gray-700">
          <div className="flex justify-center gap-8 text-center">
            <div>
              <p className="text-2xl font-bold text-gray-900 dark:text-white dark:text-white">{data?.data?.count || 0}</p>
              <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-400">{t('notifications.stats.total')}</p>
            </div>
            <div>
              <p className="text-2xl font-bold text-blue-600">{unreadCount}</p>
              <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-400">{t('notifications.stats.unread')}</p>
            </div>
            <div>
              <p className="text-2xl font-bold text-green-600">
                {(data?.data?.count || 0) - unreadCount}
              </p>
              <p className="text-sm text-gray-500 dark:text-gray-400 dark:text-gray-400">{t('notifications.stats.read')}</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}