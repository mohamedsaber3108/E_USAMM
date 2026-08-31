import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton, AdminEmptyState } from '@/components/admin/AdminShared';
import SEO from '@/components/SEO';
import client from '@/api/client';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Loader2,
  FileText,
  Search,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react';

interface AuditEntry {
  id: number;
  user_email: string;
  user_name: string;
  action: string;
  model_name: string;
  object_id: string;
  object_repr: string;
  changes: Record<string, unknown>;
  ip_address: string;
  created_at: string;
}

interface AuditResponse {
  results: AuditEntry[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

const ACTION_COLORS: Record<string, string> = {
  create: 'bg-green-100 text-green-700 border-green-200',
  update: 'bg-blue-100 text-blue-700 border-blue-200',
  delete: 'bg-red-100 text-red-700 border-red-200',
};

export default function AdminAuditLog() {
  const navigate = useNavigate();
  const { i18n } = useTranslation();
  const { isLoading: authLoading, isAdmin } = useAdminGuard();
  const isAr = i18n.language === 'ar';

  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [actionFilter, setActionFilter] = useState('all');
  const [modelFilter, setModelFilter] = useState('all');
  const pageSize = 20;

  const { data, isLoading } = useQuery<AuditResponse>({
    queryKey: ['admin-audit-log', page, search, actionFilter, modelFilter],
    queryFn: async () => {
      const params = new URLSearchParams({
        page: String(page),
        page_size: String(pageSize),
      });
      if (search) params.set('search', search);
      if (actionFilter !== 'all') params.set('action', actionFilter);
      if (modelFilter !== 'all') params.set('model', modelFilter);
      const res = await client.get<AuditResponse>(`/admin/audit-log/?${params}`);
      return res.data;
    },
    enabled: !!isAdmin,
  });

  if (authLoading) return <AdminLoadingSkeleton statCards={0} />;

  if (!isAdmin) {
    navigate('/');
    return null;
  }

  const models = data
    ? [...new Set(data.results.map(e => e.model_name))].filter(Boolean).sort()
    : [];

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO
        title={isAr ? 'سجل المراجعة' : 'Audit Log'}
        description={isAr ? 'سجل أنشطة الإدارة' : 'Admin activity audit log'}
        url="/admin/audit-log"
      />

      <AdminPageHeader
        icon={FileText}
        iconColor="text-indigo-500"
        title={isAr ? 'سجل المراجعة' : 'Audit Log'}
        subtitle={isAr ? 'تتبع جميع أنشطة الإدارة في المنصة' : 'Track all admin actions on the platform'}
      />

      {/* Filters */}
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="mb-6">
        <Card>
          <CardContent className="pt-6">
            <div className="flex flex-col md:flex-row gap-3">
              <div className="relative flex-1">
                <Search className="absolute start-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                <Input
                  placeholder={isAr ? 'بحث بالبريد أو الوصف...' : 'Search by email or description...'}
                  value={search}
                  onChange={(e) => { setSearch(e.target.value); setPage(1); }}
                  className="ps-10"
                />
              </div>
              <Select value={actionFilter} onValueChange={(v) => { setActionFilter(v); setPage(1); }}>
                <SelectTrigger className="w-full md:w-40">
                  <SelectValue placeholder={isAr ? 'الإجراء' : 'Action'} />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">{isAr ? 'الكل' : 'All Actions'}</SelectItem>
                  <SelectItem value="create">{isAr ? 'إنشاء' : 'Create'}</SelectItem>
                  <SelectItem value="update">{isAr ? 'تحديث' : 'Update'}</SelectItem>
                  <SelectItem value="delete">{isAr ? 'حذف' : 'Delete'}</SelectItem>
                </SelectContent>
              </Select>
              <Select value={modelFilter} onValueChange={(v) => { setModelFilter(v); setPage(1); }}>
                <SelectTrigger className="w-full md:w-40">
                  <SelectValue placeholder={isAr ? 'النموذج' : 'Model'} />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">{isAr ? 'الكل' : 'All Models'}</SelectItem>
                  {models.map(m => (
                    <SelectItem key={m} value={m}>{m}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </CardContent>
        </Card>
      </motion.div>

      {/* Table */}
      <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }}>
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center justify-between">
              <span>{isAr ? 'سجل الأنشطة' : 'Activity Log'}</span>
              {data && (
                <span className="text-sm font-normal text-gray-500 dark:text-gray-400">
                  {data.total} {isAr ? 'إدخال' : 'entries'}
                </span>
              )}
            </CardTitle>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <div className="flex justify-center py-12">
                <Loader2 className="w-6 h-6 animate-spin text-gray-400" />
              </div>
            ) : !data || data.results.length === 0 ? (
              <AdminEmptyState icon={FileText} message={isAr ? 'لا توجد أنشطة مسجلة' : 'No audit entries found'} />
            ) : (
              <>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-gray-200 dark:border-gray-700">
                        <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                          {isAr ? 'الوقت' : 'Time'}
                        </th>
                        <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                          {isAr ? 'المستخدم' : 'User'}
                        </th>
                        <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                          {isAr ? 'الإجراء' : 'Action'}
                        </th>
                        <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                          {isAr ? 'النموذج' : 'Model'}
                        </th>
                        <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                          {isAr ? 'الكائن' : 'Object'}
                        </th>
                        <th className="text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400">
                          {isAr ? 'IP' : 'IP'}
                        </th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.results.map(entry => (
                        <tr
                          key={entry.id}
                          className="border-b border-gray-100 dark:border-gray-800 hover:bg-gray-50 dark:hover:bg-gray-800/50"
                        >
                          <td className="py-3 px-2 text-gray-500 dark:text-gray-400 whitespace-nowrap">
                            {new Date(entry.created_at).toLocaleString(isAr ? 'ar-EG' : 'en-US', {
                              month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit',
                            })}
                          </td>
                          <td className="py-3 px-2">
                            <div>
                              <p className="font-medium text-gray-900 dark:text-white text-xs">
                                {entry.user_name || entry.user_email}
                              </p>
                              {entry.user_name && (
                                <p className="text-xs text-gray-400">{entry.user_email}</p>
                              )}
                            </div>
                          </td>
                          <td className="py-3 px-2">
                            <Badge className={`text-xs ${ACTION_COLORS[entry.action] || 'bg-gray-100 text-gray-700'}`}>
                              {entry.action}
                            </Badge>
                          </td>
                          <td className="py-3 px-2 text-gray-600 dark:text-gray-300 text-xs">
                            {entry.model_name}
                          </td>
                          <td className="py-3 px-2">
                            <p className="text-xs text-gray-700 dark:text-gray-300 max-w-48 truncate" title={entry.object_repr}>
                              {entry.object_repr}
                            </p>
                          </td>
                          <td className="py-3 px-2 text-gray-400 text-xs font-mono">
                            {entry.ip_address || '—'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {/* Pagination */}
                {data.total_pages > 1 && (
                  <div className="flex items-center justify-between mt-4 pt-4 border-t border-gray-200 dark:border-gray-700">
                    <p className="text-sm text-gray-500 dark:text-gray-400">
                      {isAr ? `صفحة ${data.page} من ${data.total_pages}` : `Page ${data.page} of ${data.total_pages}`}
                    </p>
                    <div className="flex gap-2">
                      <button
                        onClick={() => setPage(p => Math.max(1, p - 1))}
                        disabled={page <= 1}
                        className="p-2 rounded-md hover:bg-gray-100 dark:hover:bg-gray-700 disabled:opacity-30 transition-colors"
                      >
                        <ChevronLeft className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => setPage(p => Math.min(data.total_pages, p + 1))}
                        disabled={page >= data.total_pages}
                        className="p-2 rounded-md hover:bg-gray-100 dark:hover:bg-gray-700 disabled:opacity-30 transition-colors"
                      >
                        <ChevronRight className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                )}
              </>
            )}
          </CardContent>
        </Card>
      </motion.div>
    </div>
  );
}
