import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import { useAuth } from '@/contexts/AuthContext';
import SEO from '@/components/SEO';
import client from '@/api/client';
import { Badge } from '@/components/ui/badge';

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

const STATUS_LABEL: Record<string, [string, string]> = {
  draft: ['Draft', 'مسودة'],
  review: ['In review', 'قيد المراجعة'],
  published: ['Published', 'منشور'],
  retired: ['Retired', 'متقاعد'],
};

export default function AdminPracticeTemplates() {
  const navigate = useNavigate();
  const { i18n } = useTranslation();
  const { user, isLoading } = useAuth();
  const qc = useQueryClient();
  const isAr = i18n.language === 'ar';
  const isAdmin = !!(user?.is_staff || user?.is_superuser);
  const [selected, setSelected] = useState<number | null>(null);
  const [seeds, setSeeds] = useState<Seed[] | null>(null);
  const tx = (en: string, ar: string) => (isAr ? ar : en);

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
    toast.error(d || tx('The action failed', 'فشل الإجراء'));
  };

  const act = useMutation({
    mutationFn: ({ action }: { action: 'validate' | 'review' | 'publish' | 'retire' }) =>
      client.post(`${BASE}${selected}/${action}/`),
    onSuccess: () => {
      toast.success(tx('Done', 'تم'));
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
      <SEO title={tx('Practice templates', 'قوالب التدريب')} description="Review practice templates" url="/admin/practice-templates" />
      <h1 className="text-2xl font-bold mb-1">{tx('Practice templates', 'قوالب التدريب')}</h1>
      <p className="text-sm text-gray-500 mb-6">
        {tx(
          'Review the drafts, preview the seeds, run the validator, then publish.',
          'راجع المسودات، وعاين الأمثلة، ثم شغّل المدقق، ثم انشر.',
        )}
      </p>

      <div className="grid gap-6 lg:grid-cols-2">
        <section aria-label={tx('Templates', 'القوالب')}>
          {list.isLoading ? (
            <p>{tx('Loading...', 'جاري التحميل...')}</p>
          ) : rows.length === 0 ? (
            <p>{tx('No templates yet', 'لا توجد قوالب بعد')}</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b">
                  <th className="text-start py-2">{tx('Code', 'الرمز')}</th>
                  <th className="text-start py-2">{tx('Status', 'الحالة')}</th>
                  <th className="text-start py-2">{tx('Checked', 'التدقيق')}</th>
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
                        {r.code}
                      </button>
                      <span className="block text-xs text-gray-500">{isAr && r.title_ar ? r.title_ar : r.title}</span>
                    </td>
                    <td className="py-2">
                      <Badge variant="outline">
                        {(STATUS_LABEL[r.status] ?? [r.status, r.status])[isAr ? 1 : 0]} v{r.version}
                      </Badge>
                    </td>
                    <td className="py-2">
                      {r.validation === null ? '-' : r.validation.passed ? tx('Pass', 'ناجح') : tx('Fail', 'فاشل')}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

        <section aria-label={tx('Template detail', 'تفاصيل القالب')}>
          {!d ? (
            <p className="text-gray-500">{tx('Choose a template.', 'اختر قالبًا.')}</p>
          ) : (
            <div className="space-y-4">
              <h2 className="text-lg font-semibold">{d.code}</h2>
              <p dir="ltr" className="whitespace-pre-wrap text-sm">{d.stem}</p>
              <p dir="rtl" className="whitespace-pre-wrap text-sm">{d.stem_ar}</p>
              <div className="flex flex-wrap gap-2">
                <button type="button" className="border rounded px-3 py-1" disabled={preview.isPending} onClick={() => preview.mutate()}>
                  {tx('Preview 5 seeds', 'معاينة 5 أمثلة')}
                </button>
                <button type="button" className="border rounded px-3 py-1" disabled={busy || d.status === 'retired'} onClick={() => act.mutate({ action: 'validate' })}>
                  {tx('Run validator', 'تشغيل المدقق')}
                </button>
                <button type="button" className="border rounded px-3 py-1" disabled={busy || d.status !== 'draft'} onClick={() => act.mutate({ action: 'review' })}>
                  {tx('Move to review', 'نقل للمراجعة')}
                </button>
                <button type="button" className="border rounded px-3 py-1 bg-teal-600 text-white disabled:opacity-50" disabled={busy || !canPublish} onClick={() => act.mutate({ action: 'publish' })}>
                  {tx('Publish', 'نشر')}
                </button>
                <button type="button" className="border rounded px-3 py-1" disabled={busy || d.status !== 'published'} onClick={() => act.mutate({ action: 'retire' })}>
                  {tx('Retire', 'إيقاف')}
                </button>
              </div>
              {d.status === 'review' && !canPublish && (
                <p role="status" className="text-sm text-amber-700">
                  {tx('Publish needs a passing validator report.', 'النشر يحتاج تقرير مدقق ناجحًا.')}
                </p>
              )}
              {report && (
                <div data-testid="report" className="text-sm">
                  <p className="font-medium">
                    {report.passed ? tx('Validator: pass', 'المدقق: ناجح') : tx('Validator: fail', 'المدقق: فاشل')}
                    {' '}({report.seeds} {tx('seeds', 'مثال')})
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
                      <p className="text-gray-500">{tx('Key (staff only)', 'المفتاح (للمشرفين فقط)')}: {JSON.stringify(s.answer_key)}</p>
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
