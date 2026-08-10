import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import {
  Bell,
  Send,
  Users,
  Mail,
  MessageSquare,
  Plus,
  Eye,
  Edit,
  Trash2,
  RefreshCw,
  CheckCircle,
  Clock,
} from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import client from '@/api/client';
import SEO from '@/components/SEO';

// ─── Types ──────────────────────────────────────────────────────────────────

interface Notification {
  id: number;
  title: string;
  message: string;
  type: 'info' | 'success' | 'warning' | 'error';
  target: 'all' | 'students' | 'admins' | 'specific';
  status: 'draft' | 'sent' | 'scheduled';
  recipients_count: number;
  opened_count: number;
  scheduled_at?: string;
  sent_at?: string;
  created_at: string;
}

// ─── Main Component ─────────────────────────────────────────────────────────

export default function NotificationsManagement() {
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [newNotification, setNewNotification] = useState({
    title: '',
    message: '',
    type: 'info' as const,
    target: 'all' as const,
  });
  const queryClient = useQueryClient();

  // Fetch notifications
  const { data: notificationsData, isLoading, refetch } = useQuery({
    queryKey: ['admin-notifications'],
    queryFn: async () => {
      try {
        const res = await client.get('/admin/notifications/', { params: { limit: 100 } });
        return res.data?.results || res.data || [];
      } catch (error) {
        console.error('Failed to fetch notifications:', error);
        return [];
      }
    },
  });

  const notifications: Notification[] = notificationsData || [];

  // Send notification
  const sendMutation = useMutation({
    mutationFn: async (data: typeof newNotification) => {
      await client.post('/admin/notifications/', data);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-notifications'] });
      setShowCreateForm(false);
      setNewNotification({ title: '', message: '', type: 'info', target: 'all' });
    },
  });

  // Delete notification
  const deleteMutation = useMutation({
    mutationFn: async (id: number) => {
      await client.delete(`/admin/notifications/${id}/`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-notifications'] });
    },
  });

  // Stats
  const stats = {
    total: notifications.length,
    sent: notifications.filter((n) => n.status === 'sent').length,
    scheduled: notifications.filter((n) => n.status === 'scheduled').length,
    totalRecipients: notifications.reduce((sum, n) => sum + (n.recipients_count || 0), 0),
  };

  const getTypeColor = (type: string) => {
    switch (type) {
      case 'success':
        return 'bg-green-50 text-green-700 border-green-200';
      case 'warning':
        return 'bg-amber-50 text-amber-700 border-amber-200';
      case 'error':
        return 'bg-red-50 text-red-700 border-red-200';
      default:
        return 'bg-blue-50 text-blue-700 border-blue-200';
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'sent':
        return 'bg-green-50 text-green-700 border-green-200';
      case 'scheduled':
        return 'bg-amber-50 text-amber-700 border-amber-200';
      default:
        return 'bg-gray-50 text-gray-700 border-gray-200';
    }
  };

  return (
    <div className="container mx-auto px-4 py-8 max-w-7xl">
      <SEO title="Notifications Management" description="Send and manage platform notifications" />

      {/* Header */}
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="mb-8">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-gradient-to-br from-rose-400 to-pink-500 shadow-lg">
              <Bell className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-gray-800">Notifications</h1>
              <p className="text-sm text-blue-600 mt-0.5">Send announcements to platform users</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => refetch()}
              className="p-2.5 rounded-xl border border-blue-200 hover:bg-white hover:shadow-md transition-all text-gray-500 hover:text-blue-600"
            >
              <RefreshCw className="w-4 h-4" />
            </button>
            <button
              onClick={() => setShowCreateForm(!showCreateForm)}
              className="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-blue-500 to-indigo-600 text-white rounded-xl hover:shadow-lg text-sm font-medium transition-all"
            >
              <Plus className="w-4 h-4" /> Send Notification
            </button>
          </div>
        </div>
      </motion.div>

      <div className="space-y-6">
        {/* Stats Cards */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[
            { label: 'Total Sent', value: stats.total, icon: Bell, color: 'text-rose-600', bg: 'bg-rose-50' },
            { label: 'Delivered', value: stats.sent, icon: CheckCircle, color: 'text-green-600', bg: 'bg-green-50' },
            { label: 'Scheduled', value: stats.scheduled, icon: Clock, color: 'text-amber-600', bg: 'bg-amber-50' },
            { label: 'Total Recipients', value: stats.totalRecipients, icon: Users, color: 'text-blue-600', bg: 'bg-blue-50' },
          ].map((stat) => (
            <Card key={stat.label} className="border-blue-100 shadow-md bg-white">
              <CardContent className="pt-5 pb-4">
                <div className="flex items-center gap-3">
                  <div className={`p-2.5 rounded-xl ${stat.bg}`}>
                    <stat.icon className={`w-5 h-5 ${stat.color}`} />
                  </div>
                  <div>
                    <p className="text-xs text-gray-500 font-medium">{stat.label}</p>
                    <p className="text-2xl font-bold text-gray-800">{stat.value}</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </motion.div>

        {/* Create Form */}
        {showCreateForm && (
          <motion.div initial={{ opacity: 0, height: 0 }} animate={{ opacity: 1, height: 'auto' }} exit={{ opacity: 0, height: 0 }}>
            <Card className="border-blue-100 shadow-md bg-white">
              <CardContent className="pt-6 pb-6">
                <h3 className="text-lg font-semibold text-gray-800 mb-4">Send New Notification</h3>
                <div className="space-y-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">Title</label>
                    <input
                      type="text"
                      value={newNotification.title}
                      onChange={(e) => setNewNotification({ ...newNotification, title: e.target.value })}
                      placeholder="Notification title"
                      className="w-full px-4 py-2.5 border border-blue-200 rounded-xl bg-gray-50 text-sm focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">Message</label>
                    <textarea
                      value={newNotification.message}
                      onChange={(e) => setNewNotification({ ...newNotification, message: e.target.value })}
                      placeholder="Notification message"
                      rows={4}
                      className="w-full px-4 py-2.5 border border-blue-200 rounded-xl bg-gray-50 text-sm focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500"
                    />
                  </div>
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">Type</label>
                      <select
                        value={newNotification.type}
                        onChange={(e) => setNewNotification({ ...newNotification, type: e.target.value as any })}
                        className="w-full px-4 py-2.5 border border-blue-200 rounded-xl bg-white text-sm focus:ring-2 focus:ring-blue-500/20"
                      >
                        <option value="info">Info</option>
                        <option value="success">Success</option>
                        <option value="warning">Warning</option>
                        <option value="error">Error</option>
                      </select>
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">Target Audience</label>
                      <select
                        value={newNotification.target}
                        onChange={(e) => setNewNotification({ ...newNotification, target: e.target.value as any })}
                        className="w-full px-4 py-2.5 border border-blue-200 rounded-xl bg-white text-sm focus:ring-2 focus:ring-blue-500/20"
                      >
                        <option value="all">All Users</option>
                        <option value="students">Students Only</option>
                        <option value="admins">Admins Only</option>
                      </select>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 pt-2">
                    <button
                      onClick={() => sendMutation.mutate(newNotification)}
                      disabled={!newNotification.title || !newNotification.message}
                      className="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-blue-500 to-indigo-600 text-white rounded-xl hover:shadow-lg text-sm font-medium transition-all disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                      <Send className="w-4 h-4" /> Send Now
                    </button>
                    <button
                      onClick={() => setShowCreateForm(false)}
                      className="inline-flex items-center gap-2 px-4 py-2.5 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-xl text-sm font-medium transition-all"
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              </CardContent>
            </Card>
          </motion.div>
        )}

        {/* Notifications List */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0, transition: { delay: 0.1 } }}>
          {isLoading ? (
            <div className="space-y-4">
              {Array.from({ length: 5 }).map((_, i) => (
                <div key={i} className="animate-pulse bg-white rounded-xl border border-blue-100 p-6 shadow-md">
                  <div className="h-4 bg-gray-200 rounded w-3/4 mb-3" />
                  <div className="h-3 bg-gray-200 rounded w-full mb-2" />
                </div>
              ))}
            </div>
          ) : notifications.length === 0 ? (
            <Card className="border-blue-100 shadow-md bg-white">
              <CardContent className="py-16 text-center">
                <Bell className="w-12 h-12 text-gray-300 mx-auto mb-3" />
                <p className="text-gray-500 font-medium">No notifications sent yet</p>
                <p className="text-sm text-gray-400 mt-1">Send your first notification to users</p>
              </CardContent>
            </Card>
          ) : (
            <div className="space-y-4">
              {notifications.map((notification) => (
                <motion.div
                  key={notification.id}
                  initial={{ opacity: 0, scale: 0.98 }}
                  animate={{ opacity: 1, scale: 1 }}
                  className="bg-white rounded-xl border border-blue-100 shadow-md hover:shadow-lg transition-all overflow-hidden"
                >
                  <div className="p-6">
                    <div className="flex items-start justify-between gap-4 mb-3">
                      <div className="flex-1 min-w-0">
                        <h3 className="font-semibold text-gray-800 mb-1">{notification.title}</h3>
                        <p className="text-sm text-gray-600 mb-3 line-clamp-2">{notification.message}</p>
                        <div className="flex items-center gap-2 flex-wrap">
                          <Badge variant="outline" className={getTypeColor(notification.type)}>
                            {notification.type}
                          </Badge>
                          <Badge variant="outline" className={getStatusColor(notification.status)}>
                            {notification.status}
                          </Badge>
                          <span className="text-xs text-gray-500">
                            {notification.recipients_count || 0} recipients • {notification.opened_count || 0} opened
                          </span>
                        </div>
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        <button className="p-2 rounded-lg hover:bg-blue-50 text-gray-600 hover:text-blue-600 transition-colors">
                          <Eye className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => {
                            if (confirm(`Delete notification "${notification.title}"?`)) {
                              deleteMutation.mutate(notification.id);
                            }
                          }}
                          className="p-2 rounded-lg hover:bg-red-50 text-gray-600 hover:text-red-600 transition-colors"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
                    <div className="text-xs text-gray-400 pt-3 border-t border-gray-100">
                      {notification.sent_at
                        ? `Sent ${new Date(notification.sent_at).toLocaleString()}`
                        : notification.scheduled_at
                        ? `Scheduled for ${new Date(notification.scheduled_at).toLocaleString()}`
                        : `Created ${new Date(notification.created_at).toLocaleString()}`}
                    </div>
                  </div>
                </motion.div>
              ))}
            </div>
          )}
        </motion.div>
      </div>
    </div>
  );
}
