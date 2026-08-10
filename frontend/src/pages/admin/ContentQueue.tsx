import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import {
  FileText,
  Search,
  Check,
  X,
  Eye,
  Sparkles,
  Clock,
  AlertCircle,
  CheckCircle,
  XCircle,
  RefreshCw,
} from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import client from '@/api/client';
import SEO from '@/components/SEO';

// ─── Types ──────────────────────────────────────────────────────────────────

interface ContentItem {
  id: number;
  type: 'course' | 'bundle' | 'simulation' | 'challenge';
  title: string;
  description: string;
  status: 'pending' | 'approved' | 'rejected';
  quality_score: number;
  ai_generated: boolean;
  created_at: string;
  created_by: {
    id: number;
    email: string;
    first_name: string;
    last_name: string;
  };
  metadata?: Record<string, any>;
}

// ─── Main Component ─────────────────────────────────────────────────────────

export default function ContentQueue() {
  const [searchTerm, setSearchTerm] = useState('');
  const [typeFilter, setTypeFilter] = useState<string>('all');
  const [statusFilter, setStatusFilter] = useState<'all' | 'pending' | 'approved' | 'rejected'>('pending');
  const queryClient = useQueryClient();

  // Fetch content queue
  const { data: queueData, isLoading, refetch } = useQuery({
    queryKey: ['content-queue', searchTerm, typeFilter, statusFilter],
    queryFn: async () => {
      const params: Record<string, string> = { limit: '100' };
      if (searchTerm) params.search = searchTerm;
      if (typeFilter !== 'all') params.type = typeFilter;
      if (statusFilter !== 'all') params.status = statusFilter;

      try {
        const res = await client.get('/admin/content-queue/', { params });
        return res.data?.results || res.data || [];
      } catch (error) {
        console.error('Failed to fetch content queue:', error);
        return [];
      }
    },
  });

  const items: ContentItem[] = queueData || [];

  // Approve content
  const approveMutation = useMutation({
    mutationFn: async (itemId: number) => {
      await client.post(`/admin/content-queue/${itemId}/approve/`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['content-queue'] });
    },
  });

  // Reject content
  const rejectMutation = useMutation({
    mutationFn: async (itemId: number) => {
      await client.post(`/admin/content-queue/${itemId}/reject/`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['content-queue'] });
    },
  });

  // Stats
  const stats = {
    total: items.length,
    pending: items.filter((i) => i.status === 'pending').length,
    approved: items.filter((i) => i.status === 'approved').length,
    rejected: items.filter((i) => i.status === 'rejected').length,
  };

  const getTypeIcon = (type: string) => {
    switch (type) {
      case 'course':
        return '📚';
      case 'bundle':
        return '📦';
      case 'simulation':
        return '🧪';
      case 'challenge':
        return '🏆';
      default:
        return '📄';
    }
  };

  const getQualityColor = (score: number) => {
    if (score >= 80) return 'text-green-600 bg-green-50';
    if (score >= 60) return 'text-amber-600 bg-amber-50';
    return 'text-red-600 bg-red-50';
  };

  return (
    <div className="container mx-auto px-4 py-8 max-w-7xl">
      <SEO title="Content Queue" description="Review and approve AI-generated content" />

      {/* Header */}
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="mb-8">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-gradient-to-br from-emerald-400 to-teal-500 shadow-lg">
              <FileText className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-gray-800">Content Queue</h1>
              <p className="text-sm text-blue-600 mt-0.5">Review and approve AI-generated content</p>
            </div>
          </div>
          <button
            onClick={() => refetch()}
            className="inline-flex items-center gap-2 px-4 py-2.5 bg-white border border-blue-200 text-gray-700 rounded-xl hover:shadow-md text-sm font-medium transition-all"
          >
            <RefreshCw className="w-4 h-4" /> Refresh
          </button>
        </div>
      </motion.div>

      <div className="space-y-6">
        {/* Stats Cards */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[
            { label: 'Total Items', value: stats.total, icon: FileText, color: 'text-gray-600', bg: 'bg-gray-50' },
            { label: 'Pending Review', value: stats.pending, icon: Clock, color: 'text-amber-600', bg: 'bg-amber-50' },
            { label: 'Approved', value: stats.approved, icon: CheckCircle, color: 'text-green-600', bg: 'bg-green-50' },
            { label: 'Rejected', value: stats.rejected, icon: XCircle, color: 'text-red-600', bg: 'bg-red-50' },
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

        {/* Filters */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0, transition: { delay: 0.1 } }}>
          <Card className="border-blue-100 shadow-md bg-white">
            <CardContent className="pt-5 pb-5">
              <div className="flex flex-col sm:flex-row gap-3">
                <div className="relative flex-1">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                  <input
                    type="text"
                    placeholder="Search content..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    className="w-full pl-10 pr-4 py-2.5 border border-blue-200 rounded-xl bg-gray-50 text-sm focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 transition-all"
                  />
                </div>
                <select
                  value={typeFilter}
                  onChange={(e) => setTypeFilter(e.target.value)}
                  className="px-4 py-2.5 border border-blue-200 rounded-xl bg-white text-sm focus:ring-2 focus:ring-blue-500/20"
                >
                  <option value="all">All Types</option>
                  <option value="course">Courses</option>
                  <option value="bundle">Bundles</option>
                  <option value="simulation">Simulations</option>
                  <option value="challenge">Challenges</option>
                </select>
                <select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value as any)}
                  className="px-4 py-2.5 border border-blue-200 rounded-xl bg-white text-sm focus:ring-2 focus:ring-blue-500/20"
                >
                  <option value="all">All Status</option>
                  <option value="pending">Pending</option>
                  <option value="approved">Approved</option>
                  <option value="rejected">Rejected</option>
                </select>
              </div>
            </CardContent>
          </Card>
        </motion.div>

        {/* Content List */}
        <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0, transition: { delay: 0.2 } }}>
          {isLoading ? (
            <div className="space-y-4">
              {Array.from({ length: 5 }).map((_, i) => (
                <div key={i} className="animate-pulse bg-white rounded-xl border border-blue-100 p-6 shadow-md">
                  <div className="h-4 bg-gray-200 rounded w-3/4 mb-3" />
                  <div className="h-3 bg-gray-200 rounded w-full mb-2" />
                  <div className="h-3 bg-gray-200 rounded w-5/6" />
                </div>
              ))}
            </div>
          ) : items.length === 0 ? (
            <Card className="border-blue-100 shadow-md bg-white">
              <CardContent className="py-16 text-center">
                <FileText className="w-12 h-12 text-gray-300 mx-auto mb-3" />
                <p className="text-gray-500 font-medium">No content in queue</p>
                <p className="text-sm text-gray-400 mt-1">Content will appear here for review</p>
              </CardContent>
            </Card>
          ) : (
            <div className="space-y-4">
              {items.map((item) => (
                <motion.div
                  key={item.id}
                  initial={{ opacity: 0, scale: 0.98 }}
                  animate={{ opacity: 1, scale: 1 }}
                  className="bg-white rounded-xl border border-blue-100 shadow-md hover:shadow-lg transition-all overflow-hidden"
                >
                  <div className="p-6">
                    <div className="flex items-start gap-4">
                      {/* Type Icon */}
                      <div className="text-4xl shrink-0">{getTypeIcon(item.type)}</div>

                      {/* Content Info */}
                      <div className="flex-1 min-w-0">
                        <div className="flex items-start justify-between gap-4 mb-3">
                          <div className="flex-1 min-w-0">
                            <div className="flex items-center gap-2 mb-1">
                              <h3 className="font-semibold text-gray-800 truncate">{item.title}</h3>
                              {item.ai_generated && (
                                <Badge variant="outline" className="bg-purple-50 text-purple-700 border-purple-200 shrink-0">
                                  <Sparkles className="w-3 h-3 mr-1" />
                                  AI Generated
                                </Badge>
                              )}
                            </div>
                            <p className="text-xs text-gray-500 mb-2">
                              Created by {item.created_by?.first_name || 'Unknown'} • {new Date(item.created_at).toLocaleDateString()}
                            </p>
                            <p className="text-sm text-gray-600 line-clamp-2">{item.description}</p>
                          </div>

                          {/* Status & Quality */}
                          <div className="flex flex-col items-end gap-2 shrink-0">
                            <Badge
                              variant="outline"
                              className={`${
                                item.status === 'pending'
                                  ? 'bg-amber-50 text-amber-700 border-amber-200'
                                  : item.status === 'approved'
                                  ? 'bg-green-50 text-green-700 border-green-200'
                                  : 'bg-red-50 text-red-700 border-red-200'
                              }`}
                            >
                              {item.status}
                            </Badge>
                            <div className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${getQualityColor(item.quality_score)}`}>
                              Quality: {item.quality_score}%
                            </div>
                          </div>
                        </div>

                        {/* Actions */}
                        {item.status === 'pending' && (
                          <div className="flex items-center gap-2 pt-4 border-t border-gray-100">
                            <button
                              onClick={() => approveMutation.mutate(item.id)}
                              className="inline-flex items-center gap-2 px-4 py-2 bg-green-50 hover:bg-green-100 text-green-700 rounded-lg text-sm font-medium transition-all"
                            >
                              <Check className="w-4 h-4" /> Approve
                            </button>
                            <button
                              onClick={() => rejectMutation.mutate(item.id)}
                              className="inline-flex items-center gap-2 px-4 py-2 bg-red-50 hover:bg-red-100 text-red-700 rounded-lg text-sm font-medium transition-all"
                            >
                              <X className="w-4 h-4" /> Reject
                            </button>
                            <button className="inline-flex items-center gap-2 px-4 py-2 bg-blue-50 hover:bg-blue-100 text-blue-700 rounded-lg text-sm font-medium transition-all ml-auto">
                              <Eye className="w-4 h-4" /> Preview
                            </button>
                          </div>
                        )}
                      </div>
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
