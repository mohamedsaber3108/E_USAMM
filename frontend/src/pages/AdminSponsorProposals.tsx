import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Navigate, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { adminApi, type SponsorProposalRow } from '@/api/admin';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Loader2, FileText, AlertTriangle, Sparkles } from 'lucide-react';
import { Bdi } from '@/components/ui/Bdi';
import { useEnabledFlags } from '@/admin/design/useEnabledFlags';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton } from '@/components/admin/AdminShared';

function detailOf(err: unknown): string | undefined {
  const d = (err as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail;
  return typeof d === 'string' ? d : undefined;
}

export default function AdminSponsorProposals() {
  const { sponsorId } = useParams<{ sponsorId: string }>();
  const numericId = Number(sponsorId);
  const { t, i18n } = useTranslation();
  const { isLoading: authLoading, isAdmin } = useAdminGuard();
  const queryClient = useQueryClient();
  const [showForm, setShowForm] = useState(false);
  const [title, setTitle] = useState('');
  const [bodyEn, setBodyEn] = useState('');
  const [bodyAr, setBodyAr] = useState('');
  const [errorText, setErrorText] = useState('');
  const [successText, setSuccessText] = useState('');

  const { loaded: flagsLoaded, isOn } = useEnabledFlags(!!isAdmin);
  const flagOn = isOn('PROGRAMS_SPONSORS_ENABLED');

  const { data, isLoading, isError, error, refetch, isFetching } = useQuery({
    queryKey: ['sponsor-proposals', numericId],
    queryFn: async () => (await adminApi.sponsorProposals.list(numericId)).data.results,
    enabled: !!isAdmin && flagOn && !isNaN(numericId),
    retry: false,
  });

  const createProposal = useMutation({
    mutationFn: (data: { title: string; body_en?: string; body_ar?: string }) =>
      adminApi.sponsorProposals.create(numericId, data),
    onMutate: () => {
      setErrorText('');
      setSuccessText('');
    },
    onSuccess: () => {
      setSuccessText(t('sponsorProposals.created'));
      setShowForm(false);
      setTitle('');
      setBodyEn('');
      setBodyAr('');
      queryClient.invalidateQueries({ queryKey: ['sponsor-proposals', numericId] });
    },
    onError: (err) => {
      setErrorText(detailOf(err) || t('sponsorProposals.createError'));
    },
  });

  const generateDraft = useMutation({
    mutationFn: () => adminApi.sponsorProposals.aiDraft(numericId, {}),
    onMutate: () => {
      setErrorText('');
      setSuccessText('');
    },
    onSuccess: () => {
      setSuccessText(t('sponsorProposals.aiDraftStarted'));
      queryClient.invalidateQueries({ queryKey: ['sponsor-proposals', numericId] });
    },
    onError: (err) => {
      setErrorText(detailOf(err) || t('sponsorProposals.aiDraftError'));
    },
  });

  const updateStatus = useMutation({
    mutationFn: (v: { id: number; status: 'approved' | 'rejected' }) =>
      adminApi.sponsorProposals.update(v.id, { status: v.status }),
    onMutate: () => {
      setErrorText('');
      setSuccessText('');
    },
    onSuccess: (_res, v) => {
      setSuccessText(t(v.status === 'approved' ? 'sponsorProposals.approved' : 'sponsorProposals.rejected'));
      queryClient.invalidateQueries({ queryKey: ['sponsor-proposals', numericId] });
    },
    onError: (err) => {
      setErrorText(detailOf(err) || t('sponsorProposals.updateError'));
    },
  });

  if (authLoading) return <AdminLoadingSkeleton statCards={3} />;
  if (!isAdmin) return <Navigate to="/" replace />;
  if (!flagsLoaded) return <AdminLoadingSkeleton statCards={3} />;
  if (!flagOn) {
    return (
      <div className="container mx-auto px-4 py-8">
        <SEO title={t('sponsorProposals.title')} description={t('sponsorProposals.subtitle')} url="/admin/sponsors" />
        <Card>
          <CardContent className="py-16 text-center" role="status" data-testid="sponsors-flag-off">
            <AlertTriangle className="w-12 h-12 text-gray-300 dark:text-gray-600 mx-auto mb-4" aria-hidden="true" />
            <h1 className="text-lg font-semibold mb-2">{t('sponsorProposals.flagOffTitle')}</h1>
            <p className="text-gray-500 dark:text-gray-400">{t('sponsorProposals.flagOffBody')}</p>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (isNaN(numericId)) {
    return (
      <div className="container mx-auto px-4 py-8">
        <SEO title={t('sponsorProposals.title')} description={t('sponsorProposals.subtitle')} url="/admin/sponsors" />
        <Card>
          <CardContent className="py-16 text-center" role="alert">
            <AlertTriangle className="w-12 h-12 text-gray-300 dark:text-gray-600 mx-auto mb-4" aria-hidden="true" />
            <p className="text-gray-500 dark:text-gray-400">{t('sponsorProposals.invalidSponsor')}</p>
          </CardContent>
        </Card>
      </div>
    );
  }

  if ((error as { response?: { status?: number } } | null)?.response?.status === 403) {
    return (
      <div className="container mx-auto px-4 py-8">
        <SEO title={t('sponsorProposals.title')} description={t('sponsorProposals.subtitle')} url="/admin/sponsors" />
        <Card>
          <CardContent className="py-16 text-center" role="alert" data-testid="proposals-403">
            <AlertTriangle className="w-12 h-12 text-gray-300 dark:text-gray-600 mx-auto mb-4" aria-hidden="true" />
            <h1 className="text-lg font-semibold mb-2">{t('sponsorProposals.forbiddenTitle')}</h1>
            <p className="text-gray-500 dark:text-gray-400">{t('sponsorProposals.forbiddenBody')}</p>
          </CardContent>
        </Card>
      </div>
    );
  }

  const rows: SponsorProposalRow[] = data ?? [];
  const fmt = (iso: string) => new Date(iso).toLocaleString(i18n.language?.startsWith('ar') ? 'ar-EG' : 'en-US');
  const statusLabels: Record<string, string> = {
    draft: t('sponsorProposals.statuses.draft'),
    approved: t('sponsorProposals.statuses.approved'),
    rejected: t('sponsorProposals.statuses.rejected'),
  };
  const statusColors: Record<string, string> = {
    draft: 'bg-gray-100 text-gray-800 dark:bg-gray-800 dark:text-gray-200',
    approved: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200',
    rejected: 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200',
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO title={t('sponsorProposals.title')} description={t('sponsorProposals.subtitle')} url={`/admin/sponsors/${numericId}/proposals`} />
      <AdminPageHeader
        icon={FileText}
        iconColor="text-blue-600"
        title={t('sponsorProposals.title')}
        subtitle={t('sponsorProposals.subtitle')}
        actions={
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => refetch()}
              disabled={isFetching}
              className="px-4 py-2 text-sm bg-gray-100 dark:bg-gray-800 rounded-md hover:bg-gray-200 dark:hover:bg-gray-700 flex items-center gap-2 disabled:opacity-50"
            >
              {isFetching && <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />}
              {t('sponsorProposals.refresh')}
            </button>
            <button
              type="button"
              onClick={() => setShowForm(true)}
              className="px-4 py-2 text-sm bg-teal-700 text-white rounded-md hover:bg-teal-800"
            >
              {t('sponsorProposals.newDraft')}
            </button>
            <button
              type="button"
              onClick={() => generateDraft.mutate()}
              disabled={generateDraft.isPending}
              className="px-4 py-2 text-sm bg-purple-700 text-white rounded-md hover:bg-purple-800 flex items-center gap-2 disabled:opacity-50"
            >
              {generateDraft.isPending ? (
                <Loader2 className="w-4 h-4 animate-spin" aria-hidden="true" />
              ) : (
                <Sparkles className="w-4 h-4" aria-hidden="true" />
              )}
              {t('sponsorProposals.aiDraft')}
            </button>
          </div>
        }
      />

      <p role="status" aria-live="polite" className="mb-4 min-h-[1.25rem] text-sm text-green-700 dark:text-green-300 text-start">
        {successText}
      </p>
      {errorText && (
        <p role="alert" className="mb-4 text-sm text-red-600 text-start">
          {errorText}
        </p>
      )}

      {showForm && (
        <Card className="mb-6">
          <CardHeader>
            <CardTitle className="text-base">{t('sponsorProposals.newDraft')}</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <label htmlFor="proposal-title" className="block text-sm font-medium mb-1">
                {t('sponsorProposals.titleLabel')}
              </label>
              <input
                id="proposal-title"
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                className="w-full rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-sm"
                placeholder={t('sponsorProposals.titlePlaceholder')}
              />
            </div>
            <div>
              <label htmlFor="proposal-body-en" className="block text-sm font-medium mb-1">
                {t('sponsorProposals.bodyEnLabel')}
              </label>
              <textarea
                id="proposal-body-en"
                rows={4}
                value={bodyEn}
                onChange={(e) => setBodyEn(e.target.value)}
                className="w-full rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-sm"
              />
            </div>
            <div>
              <label htmlFor="proposal-body-ar" className="block text-sm font-medium mb-1">
                {t('sponsorProposals.bodyArLabel')}
              </label>
              <textarea
                id="proposal-body-ar"
                rows={4}
                value={bodyAr}
                onChange={(e) => setBodyAr(e.target.value)}
                className="w-full rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-sm"
                dir="rtl"
              />
            </div>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => createProposal.mutate({ title, body_en: bodyEn, body_ar: bodyAr })}
                disabled={createProposal.isPending || !title.trim()}
                className="px-4 py-2 text-sm bg-teal-700 text-white rounded-md hover:bg-teal-800 disabled:opacity-50"
              >
                {createProposal.isPending ? <Loader2 className="w-4 h-4 animate-spin inline mr-2" aria-hidden="true" /> : null}
                {t('sponsorProposals.saveDraft')}
              </button>
              <button
                type="button"
                onClick={() => setShowForm(false)}
                className="px-4 py-2 text-sm bg-gray-100 dark:bg-gray-800 rounded-md hover:bg-gray-200 dark:hover:bg-gray-700"
              >
                {t('sponsorProposals.cancel')}
              </button>
            </div>
          </CardContent>
        </Card>
      )}

      {isLoading ? (
        <div className="flex justify-center py-20" role="status" aria-label={t('sponsorProposals.loading')}>
          <Loader2 className="w-8 h-8 animate-spin text-gray-400" aria-hidden="true" />
        </div>
      ) : isError ? (
        <Card>
          <CardContent className="py-16 text-center" role="alert">
            <AlertTriangle className="w-12 h-12 text-gray-300 dark:text-gray-600 mx-auto mb-4" aria-hidden="true" />
            <p className="text-gray-500 dark:text-gray-400">{t('sponsorProposals.loadFailed')}</p>
          </CardContent>
        </Card>
      ) : rows.length === 0 ? (
        <p className="text-sm text-gray-500 dark:text-gray-400 text-start">
          {t('sponsorProposals.empty')}
        </p>
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {rows.map((r) => (
            <Card key={r.id} data-testid={`proposal-${r.id}`}>
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between gap-2">
                  <CardTitle className="text-base text-start">
                    <Bdi>{r.title}</Bdi>
                    {r.ai_generated && (
                      <Badge className="ml-2 bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200">
                        <Sparkles className="w-3 h-3 mr-1" aria-hidden="true" />
                        AI
                      </Badge>
                    )}
                  </CardTitle>
                  <Badge className={`shrink-0 ${statusColors[r.status] || ''}`}>
                    <Bdi>{statusLabels[r.status] || r.status}</Bdi>
                  </Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-2 text-sm text-start">
                {r.body_en && (
                  <div>
                    <p className="font-medium mb-1">{t('sponsorProposals.bodyEnLabel')}</p>
                    <p className="whitespace-pre-wrap text-gray-700 dark:text-gray-300">{r.body_en}</p>
                  </div>
                )}
                {r.body_ar && (
                  <div>
                    <p className="font-medium mb-1">{t('sponsorProposals.bodyArLabel')}</p>
                    <p className="whitespace-pre-wrap text-gray-700 dark:text-gray-300" dir="rtl">{r.body_ar}</p>
                  </div>
                )}
                <p className="text-xs text-gray-500 dark:text-gray-400">
                  {t('sponsorProposals.created')}: <bdi>{fmt(r.created_at)}</bdi>
                </p>
                {r.status === 'draft' && (
                  <div className="flex gap-2 pt-2">
                    <button
                      type="button"
                      data-testid={`approve-${r.id}`}
                      disabled={updateStatus.isPending}
                      onClick={() => updateStatus.mutate({ id: r.id, status: 'approved' })}
                      className="px-3 py-1.5 text-sm rounded-md bg-teal-700 text-white hover:bg-teal-800 disabled:opacity-50"
                    >
                      {t('sponsorProposals.approve')}
                    </button>
                    <button
                      type="button"
                      data-testid={`reject-${r.id}`}
                      disabled={updateStatus.isPending}
                      onClick={() => updateStatus.mutate({ id: r.id, status: 'rejected' })}
                      className="px-3 py-1.5 text-sm rounded-md bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700 disabled:opacity-50"
                    >
                      {t('sponsorProposals.reject')}
                    </button>
                  </div>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
