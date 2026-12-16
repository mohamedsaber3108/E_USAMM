import { useState } from 'react';
import { Navigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { Download } from 'lucide-react';
import SEO from '@/components/SEO';
import { adminApi } from '@/api/admin';
import { apiErrorText } from '@/api/aiCost';
import { Card, CardContent } from '@/components/ui/card';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton } from '@/components/admin/AdminShared';
import { useGuarded, inputClass, btnClass, primaryClass } from '@/components/admin/aiCost/useGuarded';

/** P06-S2-T05: ask for a learner export, then fetch a short-lived signed link once a second person approved it. */
export default function AdminExport() {
  const { t } = useTranslation();
  const { isLoading: authLoading, isAdmin } = useAdminGuard();
  const { ask, dialog } = useGuarded();
  const [search, setSearch] = useState('');
  const [format, setFormat] = useState<'csv' | 'xlsx'>('csv');
  const [requested, setRequested] = useState<number | null>(null);
  const [approvalId, setApprovalId] = useState('');
  const [error, setError] = useState('');

  if (authLoading) return <AdminLoadingSkeleton statCards={1} />;
  if (!isAdmin) return <Navigate to="/" replace />;

  const download = async () => {
    setError('');
    try {
      const { data } = await adminApi.access.exportLink(Number(approvalId));
      window.location.assign(data.url); // the link is valid for data.expires_in seconds and works once
    } catch (e) {
      setError(apiErrorText(e, t('adminExport.linkFailed')));
    }
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO title={t('adminExport.title')} description={t('adminExport.subtitle')} url="/admin/access/export" />
      <AdminPageHeader icon={Download} iconColor="text-teal-600" title={t('adminExport.title')} subtitle={t('adminExport.subtitle')} />
      <div className="grid gap-6 md:grid-cols-2">
        <Card><CardContent className="space-y-3 py-4 text-start">
          <h2 className="font-semibold">{t('adminExport.requestTitle')}</h2>
          <label className="block text-sm">{t('adminExport.search')}
            <input className={inputClass} value={search} maxLength={100} onChange={(e) => setSearch(e.target.value)} />
          </label>
          <label className="block text-sm">{t('adminExport.format')}
            <select className={inputClass} value={format} onChange={(e) => setFormat(e.target.value as 'csv' | 'xlsx')}>
              <option value="csv">{'CSV'}</option>
              <option value="xlsx">{'XLSX'}</option>
            </select>
          </label>
          <p className="text-xs text-gray-500">{t('adminExport.rules')}</p>
          <button type="button" className={primaryClass} disabled={!search.trim()}
            onClick={() => ask({ title: t('adminExport.requestTitle'), confirmLabel: t('adminExport.request'),
              run: async (reason) => { setRequested((await adminApi.access.exportRequest({ search: search.trim(), format, reason })).data.approval_id); } })}>
            {t('adminExport.request')}
          </button>
          {requested !== null && <p role="status" className="text-sm text-teal-700">{t('adminExport.requested', { id: requested })}</p>}
        </CardContent></Card>

        <Card><CardContent className="space-y-3 py-4 text-start">
          <h2 className="font-semibold">{t('adminExport.downloadTitle')}</h2>
          <label className="block text-sm">{t('adminExport.approvalId')}
            <input className={inputClass} inputMode="numeric" value={approvalId} onChange={(e) => setApprovalId(e.target.value.replace(/\D/g, ''))} />
          </label>
          <p className="text-xs text-gray-500">{t('adminExport.linkNote')}</p>
          <button type="button" className={btnClass} disabled={!approvalId} onClick={download}>{t('adminExport.download')}</button>
          {error && <p role="alert" className="text-sm text-red-600">{error}</p>}
        </CardContent></Card>
      </div>
      {dialog}
    </div>
  );
}
