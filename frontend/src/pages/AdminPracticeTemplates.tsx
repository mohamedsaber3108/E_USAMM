import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import { useAuth } from '@/contexts/AuthContext';
import SEO from '@/components/SEO';
import client from '@/api/client';
import { Badge } from '@/components/ui/badge';
import { Bdi } from '@/components/ui/Bdi';
import { fmtNumber } from '@/lib/formatAdmin';

// P14 T8 page: review the draft practice templates, preview seeds, run the validator, publish.

interface Summary {
  id: number;
  code: string;
  family: string;
  title: string;
  title_ar: string;
  status: string;
  version: number;
  validation: { passed: boolean | null; checked_at?: string } | null;
}

interface Report {
  passed: boolean;
  seeds: number;
  checked_at?: string;
  failures: string[];
}

interface Detail extends Summary {
  stem: string;
  stem_ar: string;
  answer_spec: unknown;
  validation_report: Report | Record<string, never>;
}

interface Seed {
  seed: number;
  stem: string;
  stem_ar: string;
  answer_key: unknown;
}

const BASE = '/practice/admin/templates/';

export default function AdminPracticeTemplates() {
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();
  const { user, isLoading } = useAuth();
  const qc = useQueryClient();
  const lang = i18n.language;
  const isAr = lang.startsWith('ar');
  const isAdmin = !!(user?.is_staff || user?.is_superuser);
  const [selected, setSelected] = useState<number | null>(null);
  const [seeds, setSeeds] = useState<Seed[] | null>(null);
  // Static label map: literal keys only, an unknown server value shows as it is.
  const statusLabel = (s: string) => {
    if (s === 'draft') return t('adminPracticeTemplates.statusDraft');
    if (s === 'review') return t('adminPracticeTemplates.statusReview');
    if (s === 'published') return t('adminPracticeTemplates.statusPublished');
    if (s === 'retired') return t('adminPracticeTemplates.statusRetired');
    return s;
  };

  const list = useQuery({
    queryKey: ['practice-admin-templates'],
    queryFn: async () => (await client.get<{ count: number; results: Summary[] }>(BASE)).data,
    enabled: isAdmin,
  });

  const detail = useQuery({
    queryKey: ['practice-admin-template', selected],
    queryFn: async () => (await client.get<Detail>(`${BASE}${selected}/`)).data,
    enabled: isAdmin && selected !== null,
  });

  const refresh = () => {
    qc.invalidateQueries({ queryKey: ['practice-admin-templates'] });
    qc.invalidateQueries({ queryKey: ['practice-admin-template', selected] });
  };

  const fail = (err: unknown) => {
    const d = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
    toast.error(d || t('adminPracticeTemplates.failed'));
  };

  const act = useMutation({
    mutationFn: ({ action }: { action: 'validate' | 'review' | 'publish' | 'retire' }) =>
      client.post(`${BASE}${selected}/${action}/`),
    onSuccess: () => {
      toast.success(t('adminPracticeTemplates.done'));
      refresh();
    },
    onError: fail,
  });

  const preview = useMutation({
    mutationFn: async () => (await client.get<{ seeds: Seed[] }>(`${BASE}${selected}/preview/`, { params: { n: 5 } })).data,
    onSuccess: (d) => setSeeds(d.seeds),
    onError: fail,
  });

  if (isLoading) return null;
  if (!isAdmin) {
    navigate('/');
    return null;
  }

  const rows = list.data?.results ?? [];
  const d = detail.data;
  const report = d && 'passed' in d.validation_report ? (d.validation_report as Report) : null;
  const canPublish = !!d && d.status === 'review' && report?.passed === true;
  const busy = act.isPending;

  return (
    <div className="container mx-auto px-4 py-8" dir={isAr ? 'rtl' : 'ltr'}>
      <SEO title={t('adminPracticeTemplates.title')} description={t('adminPracticeTemplates.seoDescription')} url="/admin/practice-templates" />
      <h1 className="text-2xl font-bold mb-1">{t('adminPracticeTemplates.title')}</h1>
      <p className="text-sm text-gray-500 mb-6">{t('adminPracticeTemplates.subtitle')}</p>

      <div className="grid gap-6 lg:grid-cols-2">
        <section aria-label={t('adminPracticeTemplates.templates')}>
          {list.isLoading ? (
            <p>{t('adminPracticeTemplates.loading')}</p>
          ) : rows.length === 0 ? (
            <p>{t('adminPracticeTemplates.empty')}</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b">
                  <th className="text-start py-2">{t('adminPracticeTemplates.colCode')}</th>
                  <th className="text-start py-2">{t('adminPracticeTemplates.colStatus')}</th>
                  <th className="text-start py-2">{t('adminPracticeTemplates.colChecked')}</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.id} className="border-b">
                    <td className="py-2">
                      <button
                        type="button"
                        className="text-teal-700 underline"
                        onClick={() => {
                          setSelected(r.id);
                          setSeeds(null);
                        }}
                      >
                        <Bdi dir="ltr">{r.code}</Bdi>
                      </button>
                      <span className="block text-xs text-gray-500"><Bdi>{isAr && r.title_ar ? r.title_ar : r.title}</Bdi></span>
                    </td>
                    <td className="py-2">
                      <Badge variant="outline">
                        {statusLabel(r.status)} {t('adminPracticeTemplates.version', { n: fmtNumber(r.version, lang) })}
                      </Badge>
                    </td>
                    <td className="py-2">
                      {r.validation === null ? '-' : r.validation.passed ? t('adminPracticeTemplates.pass') : t('adminPracticeTemplates.fail')}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

        <section aria-label={t('adminPracticeTemplates.detail')}>
          {!d ? (
            <p className="text-gray-500">{t('adminPracticeTemplates.choose')}</p>
          ) : (
            <div className="space-y-4">
              <h2 className="text-lg font-semibold"><Bdi dir="ltr">{d.code}</Bdi></h2>
              <p dir="ltr" className="whitespace-pre-wrap text-sm">{d.stem}</p>
              <p dir="rtl" className="whitespace-pre-wrap text-sm">{d.stem_ar}</p>
              <div className="flex flex-wrap gap-2">
                <button type="button" className="border rounded px-3 py-1" disabled={preview.isPending} onClick={() => preview.mutate()}>
                  {t('adminPracticeTemplates.preview')}
                </button>
                <button type="button" className="border rounded px-3 py-1" disabled={busy || d.status === 'retired'} onClick={() => act.mutate({ action: 'validate' })}>
                  {t('adminPracticeTemplates.validate')}
                </button>
                <button type="button" className="border rounded px-3 py-1" disabled={busy || d.status !== 'draft'} onClick={() => act.mutate({ action: 'review' })}>
                  {t('adminPracticeTemplates.toReview')}
                </button>
                <button type="button" className="border rounded px-3 py-1 bg-teal-600 text-white disabled:opacity-50" disabled={busy || !canPublish} onClick={() => act.mutate({ action: 'publish' })}>
                  {t('adminPracticeTemplates.publish')}
                </button>
                <button type="button" className="border rounded px-3 py-1" disabled={busy || d.status !== 'published'} onClick={() => act.mutate({ action: 'retire' })}>
                  {t('adminPracticeTemplates.retire')}
                </button>
              </div>
              {d.status === 'review' && !canPublish && (
                <p role="status" className="text-sm text-amber-700">
                  {t('adminPracticeTemplates.needsReport')}
                </p>
              )}
              {report && (
                <div data-testid="report" className="text-sm">
                  <p className="font-medium">
                    {report.passed ? t('adminPracticeTemplates.validatorPass') : t('adminPracticeTemplates.validatorFail')}
                    {' '}({t('adminPracticeTemplates.seedCount', { n: fmtNumber(report.seeds, lang) })})
                  </p>
                  {report.failures.length > 0 && (
                    <ul className="list-disc ps-5" dir="ltr">
                      {report.failures.map((f) => <li key={f}>{f}</li>)}
                    </ul>
                  )}
                </div>
              )}
              {seeds && (
                <ol data-testid="seeds" className="space-y-2 text-sm" dir="ltr">
                  {seeds.map((s) => (
                    <li key={s.seed} className="border rounded p-2">
                      <p>{s.stem}</p>
                      <p dir="auto" className="text-gray-500">{t('adminPracticeTemplates.keyStaff')}: <Bdi dir="ltr">{JSON.stringify(s.answer_key)}</Bdi></p>
                    </li>
                  ))}
                </ol>
              )}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
