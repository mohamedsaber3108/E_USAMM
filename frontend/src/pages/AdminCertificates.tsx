import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { motion } from 'framer-motion';
import { toast } from 'sonner';
import { useAuth } from '@/contexts/AuthContext';
import SEO from '@/components/SEO';
import client from '@/api/client';
import { listData } from '@/lib/listData';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { DirIcon } from '@/components/ui/DirIcon';
import { Bdi } from '@/components/ui/Bdi';
import { fmtDate, fmtNumber } from '@/lib/formatAdmin';
import {
  Award,
  FileText,
  ShieldCheck,
  ShieldOff,
  Palette,
  Star,
  ArrowLeft,
  Loader2,
  Download,
  Search,
  RotateCcw,
  CheckCircle,
  XCircle,
  Layout,
} from 'lucide-react';

// Types
interface CertificateUser {
  id: number;
  first_name: string;
  last_name: string;
  email: string;
}

interface CertificateCourse {
  id: number;
  title: string;
  slug: string;
}

interface CertificateItem {
  id: number;
  certificate_id: string;
  user: CertificateUser;
  course: CertificateCourse;
  issued_date: string;
  completion_date: string;
  final_score: number | null;
  total_xp_earned: number;
  time_spent_minutes: number;
  download_count: number;
  status: string;
  pdf_file: string | null;
  share_url: string;
  verification_code: string;
  is_public: boolean;
  is_revoked?: boolean;
  revoked_reason?: string;
  revoked_date?: string;
}

interface CertificateTemplate {
  id: number;
  name: string;
  description: string;
  is_active: boolean;
  is_default: boolean;
  orientation: string;
  primary_color: string;
  secondary_color: string;
  text_color: string;
  title_text: string;
  signature_name: string;
  signature_title: string;
  show_trophy: boolean;
  show_badge: boolean;
  show_qr_code: boolean;
  usage_count: number;
  created_at: string;
  updated_at: string;
}

const STATUS_COLORS: Record<string, string> = {
  valid: 'bg-green-100 text-green-700 border-green-200',
  revoked: 'bg-red-100 text-red-700 border-red-200',
};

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
              <p className="text-2xl font-bold text-gray-900 dark:text-white mt-1">
                <Bdi>{value}</Bdi>
              </p>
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

export default function AdminCertificates() {
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const { user, isLoading: authLoading } = useAuth();
  const queryClient = useQueryClient();
  const isAdmin = user?.is_staff === true;

  const [statusFilter, setStatusFilter] = useState<string>('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [revokeTarget, setRevokeTarget] = useState<CertificateItem | null>(null);
  const [revokeReason, setRevokeReason] = useState('');

  // Fetch all certificates
  const { data: certificates = [], isLoading: certsLoading } = useQuery<CertificateItem[]>({
    queryKey: ['admin-certificates', statusFilter, searchQuery],
    queryFn: async () => {
      const params: Record<string, string> = {};
      if (statusFilter !== 'all') params.status = statusFilter;
      if (searchQuery) params.search = searchQuery;
      const res = await client.get('/courses/admin/certificates/', { params });
      return listData<CertificateItem>(res.data);
    },
    enabled: !!isAdmin,
  });

  // Fetch certificate templates
  const { data: templates = [], isLoading: templatesLoading } = useQuery<CertificateTemplate[]>({
    queryKey: ['admin-certificate-templates'],
    queryFn: async () => {
      const res = await client.get('/courses/admin/certificate-templates/');
      return listData<CertificateTemplate>(res.data);
    },
    enabled: !!isAdmin,
  });

  // Revoke mutation
  const revokeMutation = useMutation({
    mutationFn: async ({ id, reason }: { id: number; reason: string }) => {
      const res = await client.post(`/courses/admin/certificates/${id}/revoke/`, { reason });
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-certificates'] });
      toast.success(t('adminCertificates.toast.revoked'));
      setRevokeTarget(null);
      setRevokeReason('');
    },
    onError: () => {
      toast.error(t('adminCertificates.toast.revokeFailed'));
    },
  });

  // Unrevoke mutation
  const unrevokeMutation = useMutation({
    mutationFn: async (id: number) => {
      const res = await client.post(`/courses/admin/certificates/${id}/unrevoke/`);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-certificates'] });
      toast.success(t('adminCertificates.toast.restored'));
    },
    onError: () => {
      toast.error(t('adminCertificates.toast.restoreFailed'));
    },
  });

  // Set default template mutation
  const setDefaultMutation = useMutation({
    mutationFn: async (id: number) => {
      const res = await client.post(`/courses/admin/certificate-templates/${id}/set-default/`);
      return res.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-certificate-templates'] });
      toast.success(t('adminCertificates.toast.defaultSet'));
    },
    onError: () => {
      toast.error(t('adminCertificates.toast.defaultFailed'));
    },
  });

  // Delete template mutation
  const deleteTemplateMutation = useMutation({
    mutationFn: async (id: number) => {
      await client.delete(`/courses/admin/certificate-templates/${id}/`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin-certificate-templates'] });
      toast.success(t('adminCertificates.toast.deleted'));
    },
    onError: () => {
      toast.error(t('adminCertificates.toast.deleteFailed'));
    },
  });

  if (authLoading) return <LoadingSkeleton />;
  if (!isAdmin) {
    return (
      <div className="container mx-auto px-4 py-16 text-center">
        <ShieldOff className="w-16 h-16 text-red-400 mx-auto mb-4" />
        <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-2">
          {t('adminCertificates.unauthorized')}
        </h1>
        <p className="text-gray-500">{t('adminCertificates.adminsOnly')}</p>
      </div>
    );
  }

  const totalCertificates = certificates.length;
  const validCerts = certificates.filter(c => c.status === 'valid').length;
  const revokedCerts = certificates.filter(c => c.status === 'revoked').length;
  const activeTemplates = templates.filter(tpl => tpl.is_active).length;

  const thStart = 'text-start py-3 px-2 font-medium text-gray-500 dark:text-gray-400';

  return (
    <>
      <SEO title={t('adminCertificates.title')} />
      <div className="container mx-auto px-4 py-8">
        {/* Header */}
        <div className="flex items-center gap-4 mb-6">
          <button
            onClick={() => navigate('/admin')}
            aria-label={t('adminCertificates.back')}
            className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
          >
            <DirIcon><ArrowLeft className="w-5 h-5" /></DirIcon>
          </button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
              {t('adminCertificates.title')}
            </h1>
            <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
              {t('adminCertificates.subtitle')}
            </p>
          </div>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          <StatCard
            title={t('adminCertificates.stats.total')}
            value={fmtNumber(totalCertificates, lang)}
            icon={Award}
            color="bg-blue-50 text-blue-600 dark:bg-blue-900/30 dark:text-blue-400"
          />
          <StatCard
            title={t('adminCertificates.stats.valid')}
            value={fmtNumber(validCerts, lang)}
            icon={ShieldCheck}
            color="bg-green-50 text-green-600 dark:bg-green-900/30 dark:text-green-400"
          />
          <StatCard
            title={t('adminCertificates.stats.revoked')}
            value={fmtNumber(revokedCerts, lang)}
            icon={ShieldOff}
            color="bg-red-50 text-red-600 dark:bg-red-900/30 dark:text-red-400"
          />
          <StatCard
            title={t('adminCertificates.stats.templates')}
            value={fmtNumber(activeTemplates, lang)}
            icon={Palette}
            color="bg-purple-50 text-purple-600 dark:bg-purple-900/30 dark:text-purple-400"
          />
        </div>

        {/* Tabs */}
        <Tabs defaultValue="certificates" className="space-y-6">
          <TabsList>
            <TabsTrigger value="certificates">
              <Award className="w-4 h-4 me-2" />
              {t('adminCertificates.tabs.certificates')}
            </TabsTrigger>
            <TabsTrigger value="templates">
              <Palette className="w-4 h-4 me-2" />
              {t('adminCertificates.tabs.templates')}
            </TabsTrigger>
          </TabsList>

          {/* === Certificates Tab === */}
          <TabsContent value="certificates">
            <Card>
              <CardHeader>
                <div className="flex flex-col sm:flex-row justify-between gap-4">
                  <CardTitle className="text-lg">
                    {t('adminCertificates.list.title')}
                  </CardTitle>
                  <div className="flex gap-2 flex-wrap">
                    {/* Search */}
                    <div className="relative">
                      <Search className="absolute start-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
                      <input
                        type="text"
                        placeholder={t('adminCertificates.list.search')}
                        aria-label={t('adminCertificates.list.search')}
                        value={searchQuery}
                        onChange={e => setSearchQuery(e.target.value)}
                        dir="auto"
                        className="ps-9 pe-3 py-2 border rounded-lg text-sm bg-white dark:bg-gray-800 dark:border-gray-600 w-48"
                      />
                    </div>
                    {/* Status filter */}
                    <select
                      value={statusFilter}
                      onChange={e => setStatusFilter(e.target.value)}
                      aria-label={t('adminCertificates.cols.status')}
                      className="border rounded-lg px-3 py-2 text-sm bg-white dark:bg-gray-800 dark:border-gray-600"
                    >
                      <option value="all">{t('adminCertificates.list.filterAll')}</option>
                      <option value="valid">{t('adminCertificates.list.filterValid')}</option>
                      <option value="revoked">{t('adminCertificates.list.filterRevoked')}</option>
                    </select>
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                {certsLoading ? (
                  <div className="flex justify-center py-12">
                    <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
                  </div>
                ) : certificates.length === 0 ? (
                  <EmptyState
                    message={t('adminCertificates.list.empty')}
                    icon={Award}
                  />
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b dark:border-gray-700">
                          <th className={thStart}>{t('adminCertificates.cols.id')}</th>
                          <th className={thStart}>{t('adminCertificates.cols.user')}</th>
                          <th className={thStart}>{t('adminCertificates.cols.course')}</th>
                          <th className={thStart}>{t('adminCertificates.cols.score')}</th>
                          <th className={thStart}>{t('adminCertificates.cols.downloads')}</th>
                          <th className={thStart}>{t('adminCertificates.cols.issued')}</th>
                          <th className={thStart}>{t('adminCertificates.cols.status')}</th>
                          <th className={thStart}>{t('adminCertificates.cols.actions')}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {certificates.map(cert => (
                          <motion.tr
                            key={cert.id}
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            className="border-b dark:border-gray-700/50 hover:bg-gray-50 dark:hover:bg-gray-800/50"
                          >
                            <td className="py-3 px-2">
                              <Bdi className="font-mono text-xs" dir="ltr">{cert.certificate_id}</Bdi>
                            </td>
                            <td className="py-3 px-2">
                              <div>
                                <p className="font-medium text-gray-900 dark:text-white">
                                  <Bdi>{cert.user.first_name} {cert.user.last_name}</Bdi>
                                </p>
                                <p className="text-xs text-gray-500"><Bdi dir="ltr">{cert.user.email}</Bdi></p>
                              </div>
                            </td>
                            <td className="py-3 px-2 max-w-[200px] truncate">
                              <Bdi>{cert.course.title}</Bdi>
                            </td>
                            <td className="py-3 px-2">
                              {cert.final_score != null ? <Bdi>{`${fmtNumber(cert.final_score, lang)}%`}</Bdi> : '—'}
                            </td>
                            <td className="py-3 px-2">
                              <span className="inline-flex items-center gap-1">
                                <Download className="w-3 h-3" />
                                <Bdi>{fmtNumber(cert.download_count, lang)}</Bdi>
                              </span>
                            </td>
                            <td className="py-3 px-2 text-xs text-gray-500">
                              <Bdi>{fmtDate(cert.issued_date, lang)}</Bdi>
                            </td>
                            <td className="py-3 px-2">
                              <Badge
                                variant="outline"
                                className={STATUS_COLORS[cert.status] || 'bg-gray-100 text-gray-700'}
                              >
                                {cert.status === 'valid'
                                  ? t('adminCertificates.status.valid')
                                  : t('adminCertificates.status.revoked')}
                              </Badge>
                            </td>
                            <td className="py-3 px-2">
                              {cert.status === 'valid' ? (
                                <button
                                  onClick={() => setRevokeTarget(cert)}
                                  className="text-red-600 hover:text-red-700 text-xs font-medium inline-flex items-center gap-1"
                                >
                                  <XCircle className="w-3.5 h-3.5" />
                                  {t('adminCertificates.actions.revoke')}
                                </button>
                              ) : (
                                <button
                                  onClick={() => unrevokeMutation.mutate(cert.id)}
                                  disabled={unrevokeMutation.isPending}
                                  className="text-green-600 hover:text-green-700 text-xs font-medium inline-flex items-center gap-1 disabled:opacity-50"
                                >
                                  <RotateCcw className="w-3.5 h-3.5" />
                                  {t('adminCertificates.actions.restore')}
                                </button>
                              )}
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

          {/* === Templates Tab === */}
          <TabsContent value="templates">
            <Card>
              <CardHeader>
                <CardTitle className="text-lg">
                  {t('adminCertificates.templates.title')}
                </CardTitle>
              </CardHeader>
              <CardContent>
                {templatesLoading ? (
                  <div className="flex justify-center py-12">
                    <Loader2 className="w-8 h-8 animate-spin text-gray-400" />
                  </div>
                ) : templates.length === 0 ? (
                  <EmptyState
                    message={t('adminCertificates.templates.empty')}
                    icon={Palette}
                  />
                ) : (
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {templates.map(template => (
                      <motion.div
                        key={template.id}
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                      >
                        <Card className="relative overflow-hidden">
                          {/* Color strip */}
                          <div
                            className="h-2"
                            style={{ background: `linear-gradient(to right, ${template.primary_color}, ${template.secondary_color})` }}
                          />
                          <CardContent className="pt-4 pb-4 space-y-3">
                            <div className="flex items-start justify-between">
                              <div>
                                <h3 className="font-semibold text-gray-900 dark:text-white">
                                  <Bdi>{template.name}</Bdi>
                                </h3>
                                {template.description && (
                                  <p className="text-xs text-gray-500 mt-1 line-clamp-2" dir="auto">
                                    {template.description}
                                  </p>
                                )}
                              </div>
                              <div className="flex gap-1">
                                {template.is_default && (
                                  <Badge variant="outline" className="bg-amber-50 text-amber-700 border-amber-200 text-[10px]">
                                    <Star className="w-3 h-3 me-1" />
                                    {t('adminCertificates.templates.default')}
                                  </Badge>
                                )}
                                <Badge
                                  variant="outline"
                                  className={template.is_active
                                    ? 'bg-green-50 text-green-700 border-green-200 text-[10px]'
                                    : 'bg-gray-50 text-gray-500 border-gray-200 text-[10px]'}
                                >
                                  {template.is_active
                                    ? t('adminCertificates.templates.active')
                                    : t('adminCertificates.templates.inactive')}
                                </Badge>
                              </div>
                            </div>

                            {/* Template info grid */}
                            <div className="grid grid-cols-2 gap-2 text-xs text-gray-500">
                              <div className="flex items-center gap-1">
                                <Layout className="w-3 h-3" />
                                {template.orientation === 'landscape'
                                  ? t('adminCertificates.templates.landscape')
                                  : t('adminCertificates.templates.portrait')}
                              </div>
                              <div className="flex items-center gap-1">
                                <FileText className="w-3 h-3" />
                                {t('adminCertificates.templates.used')} <Bdi>{fmtNumber(template.usage_count, lang)}</Bdi>
                              </div>
                              <div className="flex items-center gap-1">
                                {template.show_qr_code && <CheckCircle className="w-3 h-3 text-green-500" />}
                                {!template.show_qr_code && <XCircle className="w-3 h-3 text-gray-400" />}
                                {t('adminCertificates.templates.qr')}
                              </div>
                              <div className="flex items-center gap-1">
                                {template.show_trophy && <CheckCircle className="w-3 h-3 text-green-500" />}
                                {!template.show_trophy && <XCircle className="w-3 h-3 text-gray-400" />}
                                {t('adminCertificates.templates.trophy')}
                              </div>
                            </div>

                            {/* Color swatches */}
                            <div className="flex items-center gap-2">
                              <div
                                className="w-5 h-5 rounded-full border border-gray-200"
                                style={{ backgroundColor: template.primary_color }}
                                title={t('adminCertificates.templates.primaryColor')}
                              />
                              <div
                                className="w-5 h-5 rounded-full border border-gray-200"
                                style={{ backgroundColor: template.secondary_color }}
                                title={t('adminCertificates.templates.secondaryColor')}
                              />
                              <div
                                className="w-5 h-5 rounded-full border border-gray-200"
                                style={{ backgroundColor: template.text_color }}
                                title={t('adminCertificates.templates.textColor')}
                              />
                              <span className="ms-auto text-[10px] text-gray-400">
                                <Bdi>{template.signature_name}</Bdi>
                              </span>
                            </div>

                            {/* Actions */}
                            <div className="flex gap-2 pt-1">
                              {!template.is_default && (
                                <button
                                  onClick={() => setDefaultMutation.mutate(template.id)}
                                  disabled={setDefaultMutation.isPending}
                                  className="text-xs px-2 py-1 rounded bg-amber-50 text-amber-700 hover:bg-amber-100 disabled:opacity-50 inline-flex items-center gap-1"
                                >
                                  <Star className="w-3 h-3" />
                                  {t('adminCertificates.actions.setDefault')}
                                </button>
                              )}
                              {template.usage_count === 0 && !template.is_default && (
                                <button
                                  onClick={() => {
                                    if (confirm(t('adminCertificates.templates.confirmDelete'))) {
                                      deleteTemplateMutation.mutate(template.id);
                                    }
                                  }}
                                  disabled={deleteTemplateMutation.isPending}
                                  className="text-xs px-2 py-1 rounded bg-red-50 text-red-600 hover:bg-red-100 disabled:opacity-50 inline-flex items-center gap-1"
                                >
                                  <XCircle className="w-3 h-3" />
                                  {t('adminCertificates.actions.delete')}
                                </button>
                              )}
                            </div>
                          </CardContent>
                        </Card>
                      </motion.div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>

        {/* Revoke Modal */}
        {revokeTarget && (
          <div className="fixed inset-0 z-[70] flex items-center justify-center bg-black/50">
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              className="bg-white dark:bg-gray-900 rounded-xl p-6 w-full max-w-md mx-4 shadow-xl"
            >
              <h3 className="text-lg font-bold text-gray-900 dark:text-white mb-2">
                {t('adminCertificates.revokeModal.title')}
              </h3>
              <p className="text-sm text-gray-500 mb-1">
                <Bdi className="font-mono text-xs" dir="ltr">{revokeTarget.certificate_id}</Bdi>
              </p>
              <p className="text-sm text-gray-500 mb-4">
                <Bdi>{revokeTarget.user.first_name} {revokeTarget.user.last_name}</Bdi> — <Bdi>{revokeTarget.course.title}</Bdi>
              </p>
              <textarea
                value={revokeReason}
                onChange={e => setRevokeReason(e.target.value)}
                placeholder={t('adminCertificates.revokeModal.reason')}
                aria-label={t('adminCertificates.revokeModal.reason')}
                dir="auto"
                className="w-full border rounded-lg p-3 text-sm mb-4 bg-white dark:bg-gray-800 dark:border-gray-600 resize-none"
                rows={3}
              />
              <div className="flex gap-3 justify-end">
                <button
                  onClick={() => { setRevokeTarget(null); setRevokeReason(''); }}
                  className="px-4 py-2 text-sm rounded-lg border hover:bg-gray-50 dark:hover:bg-gray-800"
                >
                  {t('adminCertificates.actions.cancel')}
                </button>
                <button
                  onClick={() => revokeMutation.mutate({ id: revokeTarget.id, reason: revokeReason })}
                  disabled={revokeMutation.isPending}
                  className="px-4 py-2 text-sm rounded-lg bg-red-600 text-white hover:bg-red-700 disabled:opacity-50 inline-flex items-center gap-2"
                >
                  {revokeMutation.isPending && <Loader2 className="w-4 h-4 animate-spin" />}
                  {t('adminCertificates.actions.confirmRevoke')}
                </button>
              </div>
            </motion.div>
          </div>
        )}
      </div>
    </>
  );
}
