import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import {
  Package,
  Search,
  Plus,
  Eye,
  Edit,
  Trash2,
  Copy,
  ToggleLeft,
  ToggleRight,
  Sparkles,
  RefreshCw,
  Users,
  BookOpen,
  DollarSign,
  TrendingUp,
} from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import client from '@/api/client';
import SEO from '@/components/SEO';
import { useNavigate } from 'react-router-dom';

// ─── Types ──────────────────────────────────────────────────────────────────

interface Bundle {
  id: number;
  title: string;
  slug: string;
  description: string;
  courses: Array<{ id: number; title: string }>;
  is_published: boolean;
  price: string;
  discount_percentage: number;
  total_courses: number;
  enrollment_count: number;
  created_at: string;
  updated_at: string;
}

// ─── Animations ─────────────────────────────────────────────────────────────

const containerVariants = {
  hidden: { opacity: 0 },
  visible: { opacity: 1, transition: { staggerChildren: 0.03 } },
};

const itemVariants = {
  hidden: { opacity: 0, y: 10 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.3 } },
};

// ─── Main Component ─────────────────────────────────────────────────────────

export default function BundlesManagement() {
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState<'all' | 'published' | 'draft'>('all');
  const queryClient = useQueryClient();
  const navigate = useNavigate();

  // Fetch bundles
  const { data: bundlesData, isLoading, refetch } = useQuery({
    queryKey: ['admin-bundles', searchTerm, statusFilter],
    queryFn: async () => {
      const params: Record<string, string | number> = { limit: 100 };
      if (searchTerm) params.search = searchTerm;
      if (statusFilter !== 'all') params.is_published = statusFilter === 'published' ? 'true' : 'false';

      try {
        const res = await client.get('/bundles/', { params });
        return res.data?.results || res.data || [];
      } catch (error) {
        console.error('Failed to fetch bundles:', error);
        return [];
      }
    },
  });

  const bundles: Bundle[] = bundlesData || [];

  // Toggle publish status
  const togglePublishMutation = useMutation({
    mutationFn: async ({ bundleId, published }: { bundleId: number; published: boolean }) => {
      await client.patch(`/bundles/${bundleId}/`, { is_published: published });
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-bundles'] });
    },
  });

  // Delete bundle
  const deleteMutation = useMutation({
    mutationFn: async (bundleId: number) => {
      await client.delete(`/bundles/${bundleId}/`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-bundles'] });
    },
  });

  // Stats
  const stats = {
    total: bundles.length,
    published: bundles.filter((b) => b.is_published).length,
    draft: bundles.filter((b) => !b.is_published).length,
    totalRevenue: bundles.reduce((sum, b) => sum + (parseFloat(b.price) * (b.enrollment_count || 0)), 0),
  };

  return (
    <div className="container mx-auto px-4 py-8 max-w-7xl">
      <SEO title="Bundles Management" description="Manage course bundles" />

      {/* Header */}
      <motion.div initial={{ opacity: 0, y: -10 }} animate={{ opacity: 1, y: 0 }} className="mb-8">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-xl bg-gradient-to-br from-purple-400 to-pink-500 shadow-lg">
              <Package className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-gray-800">Bundles Management</h1>
              <p className="text-sm text-blue-600 mt-0.5">Create and manage course bundles</p>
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
              onClick={() => navigate('/control/ai-workspace')}
              className="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-purple-500 to-violet-600 text-white rounded-xl hover:shadow-lg text-sm font-medium transition-all"
            >
              <Sparkles className="w-4 h-4" /> AI Generate
            </button>
            <button className="inline-flex items-center gap-2 px-4 py-2.5 bg-gradient-to-r from-blue-500 to-indigo-600 text-white rounded-xl hover:shadow-lg text-sm font-medium transition-all">
              <Plus className="w-4 h-4" /> Create Bundle
            </button>
          </div>
        </div>
      </motion.div>

      <motion.div variants={containerVariants} initial="hidden" animate="visible" className="space-y-6">
        {/* Stats Cards */}
        <motion.div variants={itemVariants} className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {[
            { label: 'Total Bundles', value: stats.total, icon: Package, color: 'text-purple-600', bg: 'bg-purple-50' },
            { label: 'Published', value: stats.published, icon: Eye, color: 'text-green-600', bg: 'bg-green-50' },
            { label: 'Draft', value: stats.draft, icon: Edit, color: 'text-gray-600', bg: 'bg-gray-50' },
            {
              label: 'Est. Revenue',
              value: `$${stats.totalRevenue.toFixed(0)}`,
              icon: DollarSign,
              color: 'text-emerald-600',
              bg: 'bg-emerald-50',
            },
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
        <motion.div variants={itemVariants}>
          <Card className="border-blue-100 shadow-md bg-white">
            <CardContent className="pt-5 pb-5">
              <div className="flex flex-col sm:flex-row gap-3">
                <div className="relative flex-1">
                  <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                  <input
                    type="text"
                    placeholder="Search bundles..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    className="w-full pl-10 pr-4 py-2.5 border border-blue-200 rounded-xl bg-gray-50 text-sm focus:ring-2 focus:ring-blue-500/20 focus:border-blue-500 transition-all"
                  />
                </div>
                <select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value as any)}
                  className="px-4 py-2.5 border border-blue-200 rounded-xl bg-white text-sm focus:ring-2 focus:ring-blue-500/20"
                >
                  <option value="all">All Status</option>
                  <option value="published">Published</option>
                  <option value="draft">Draft</option>
                </select>
              </div>
            </CardContent>
          </Card>
        </motion.div>

        {/* Bundles Grid */}
        <motion.div variants={itemVariants}>
          {isLoading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {Array.from({ length: 6 }).map((_, i) => (
                <div key={i} className="animate-pulse bg-white rounded-xl border border-blue-100 p-5 shadow-md">
                  <div className="h-4 bg-gray-200 rounded w-3/4 mb-3" />
                  <div className="h-3 bg-gray-200 rounded w-full mb-2" />
                  <div className="h-3 bg-gray-200 rounded w-5/6" />
                </div>
              ))}
            </div>
          ) : bundles.length === 0 ? (
            <Card className="border-blue-100 shadow-md bg-white">
              <CardContent className="py-16 text-center">
                <Package className="w-12 h-12 text-gray-300 mx-auto mb-3" />
                <p className="text-gray-500 font-medium">No bundles found</p>
                <p className="text-sm text-gray-400 mt-1">Create your first bundle or adjust filters</p>
              </CardContent>
            </Card>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {bundles.map((bundle) => (
                <motion.div
                  key={bundle.id}
                  initial={{ opacity: 0, scale: 0.95 }}
                  animate={{ opacity: 1, scale: 1 }}
                  whileHover={{ y: -4 }}
                  className="bg-white rounded-xl border border-blue-100 shadow-md hover:shadow-lg transition-all overflow-hidden"
                >
                  {/* Card Header */}
                  <div className="h-2 bg-gradient-to-r from-purple-400 to-pink-500" />

                  <div className="p-5">
                    {/* Title & Status */}
                    <div className="flex items-start justify-between mb-3">
                      <div className="flex-1 min-w-0">
                        <h3 className="font-semibold text-gray-800 mb-1 truncate">{bundle.title}</h3>
                        <p className="text-xs text-gray-500">{bundle.total_courses || bundle.courses?.length || 0} courses</p>
                      </div>
                      <Badge
                        variant="outline"
                        className={`ml-2 shrink-0 text-xs ${
                          bundle.is_published
                            ? 'bg-green-50 text-green-700 border-green-200'
                            : 'bg-gray-100 text-gray-600 border-gray-200'
                        }`}
                      >
                        {bundle.is_published ? 'Published' : 'Draft'}
                      </Badge>
                    </div>

                    {/* Description */}
                    <p className="text-sm text-gray-600 mb-4 line-clamp-2">{bundle.description}</p>

                    {/* Meta Info */}
                    <div className="flex items-center gap-4 mb-4 text-xs text-gray-500">
                      <div className="flex items-center gap-1">
                        <DollarSign className="w-3.5 h-3.5" />
                        <span>{bundle.price}</span>
                      </div>
                      <div className="flex items-center gap-1">
                        <Users className="w-3.5 h-3.5" />
                        <span>{bundle.enrollment_count || 0} enrolled</span>
                      </div>
                      {bundle.discount_percentage > 0 && (
                        <div className="flex items-center gap-1">
                          <TrendingUp className="w-3.5 h-3.5 text-green-500" />
                          <span>{bundle.discount_percentage}% off</span>
                        </div>
                      )}
                    </div>

                    {/* Actions */}
                    <div className="flex items-center gap-2 pt-4 border-t border-gray-100">
                      <button
                        onClick={() => togglePublishMutation.mutate({ bundleId: bundle.id, published: !bundle.is_published })}
                        className={`flex-1 inline-flex items-center justify-center gap-2 px-3 py-2 rounded-lg text-xs font-medium transition-all ${
                          bundle.is_published
                            ? 'bg-gray-100 hover:bg-gray-200 text-gray-700'
                            : 'bg-green-50 hover:bg-green-100 text-green-700'
                        }`}
                      >
                        {bundle.is_published ? (
                          <>
                            <ToggleLeft className="w-4 h-4" /> Unpublish
                          </>
                        ) : (
                          <>
                            <ToggleRight className="w-4 h-4" /> Publish
                          </>
                        )}
                      </button>
                      <a
                        href={`/bundles/${bundle.id}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="p-2 rounded-lg hover:bg-blue-50 text-gray-600 hover:text-blue-600 transition-colors"
                      >
                        <Eye className="w-4 h-4" />
                      </a>
                      <button className="p-2 rounded-lg hover:bg-blue-50 text-gray-600 hover:text-blue-600 transition-colors">
                        <Edit className="w-4 h-4" />
                      </button>
                      <button className="p-2 rounded-lg hover:bg-blue-50 text-gray-600 hover:text-gray-800 transition-colors">
                        <Copy className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => {
                          if (confirm(`Delete "${bundle.title}"?`)) {
                            deleteMutation.mutate(bundle.id);
                          }
                        }}
                        className="p-2 rounded-lg hover:bg-red-50 text-gray-600 hover:text-red-600 transition-colors"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                </motion.div>
              ))}
            </div>
          )}
        </motion.div>
      </motion.div>
    </div>
  );
}
