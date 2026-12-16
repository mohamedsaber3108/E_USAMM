import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import { useAuth } from '@/contexts/AuthContext';
import SEO from '@/components/SEO';
import client from '@/api/client';
import { Badge } from '@/components/ui/badge';
import { Bdi } from '@/components/ui/Bdi';

// Staff view of v2 simulation scenarios: briefing, advisors, draft or published. Publish is for super admins.

interface Presentation {
  id: number;
  locale: string;
  status: string;
  title: string;
  role: string;
  context: string;
}

interface Advisor {
  key: string;
  name_en: string;
  name_ar: string;
}

interface Scenario {
  scenario: string;
  status: string;
  presentations: Presentation[];
  advisors: Advisor[];
}

const URL = '/simulations/admin/scenarios/';

export default function AdminScenarios() {
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();
  const { user, isLoading } = useAuth();
  const qc = useQueryClient();
  const isAr = i18n.language === 'ar';
  const isAdmin = !!(user?.is_staff || user?.is_superuser);
  const isSuper = !!user?.is_superuser;

  const list = useQuery({
    queryKey: ['admin-scenarios'],
    queryFn: async () => (await client.get<{ count: number; results: Scenario[] }>(URL)).data,
    enabled: isAdmin,
  });

  const publish = useMutation({
    mutationFn: (ids: number[]) => client.post(`${URL}publish/`, { ids }),
    onSuccess: () => {
      toast.success(t('adminScenarios.published'));
      qc.invalidateQueries({ queryKey: ['admin-scenarios'] });
    },
    onError: (err: unknown) => {
      const d = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      toast.error(d || t('adminScenarios.failed'));
    },
  });

  if (isLoading) return null;
  if (!isAdmin) {
    navigate('/');
    return null;
  }

  const rows = list.data?.results ?? [];
  const label = (s: string) => (s === 'published' ? t('adminScenarios.published') : t('adminScenarios.draft'));

  return (
    <div className="container mx-auto px-4 py-8" dir={isAr ? 'rtl' : 'ltr'}>
      <SEO title={t('adminScenarios.title')} description={t('adminScenarios.seoDescription')} url="/admin/simulations/scenarios" />
      <h1 className="text-2xl font-bold mb-1">{t('adminScenarios.title')}</h1>
      <p className="text-sm text-gray-500 mb-6">{t('adminScenarios.subtitle')}</p>

      {list.isLoading ? (
        <p>{t('adminScenarios.loading')}</p>
      ) : rows.length === 0 ? (
        <p>{t('adminScenarios.empty')}</p>
      ) : (
        <ul className="space-y-4">
          {rows.map((s) => {
            const drafts = s.presentations.filter((p) => p.status !== 'published').map((p) => p.id);
            return (
              <li key={s.scenario} className="rounded border p-4">
                <div className="flex items-center gap-3">
                  <h2 className="font-semibold"><Bdi dir="ltr">{s.scenario}</Bdi></h2>
                  <Badge variant="outline">{label(s.status)}</Badge>
                  {isSuper && drafts.length > 0 && (
                    <button
                      type="button"
                      className="ms-auto rounded bg-teal-700 px-3 py-1 text-white disabled:opacity-50"
                      disabled={publish.isPending}
                      aria-label={t('adminScenarios.publishAria', { name: s.scenario })}
                      onClick={() => publish.mutate(drafts)}
                    >
                      {t('adminScenarios.publish')}
                    </button>
                  )}
                </div>
                <div className="mt-3 grid gap-3 md:grid-cols-2">
                  <div>
                    <h3 className="text-sm font-medium">{t('adminScenarios.briefing')}</h3>
                    <ul className="text-sm">
                      {s.presentations.map((p) => (
                        <li key={p.id}>
                          <Bdi dir="ltr" className="uppercase">{p.locale}</Bdi> · <Bdi>{p.title || '-'}</Bdi> · <Bdi>{p.role || '-'}</Bdi> · {label(p.status)}
                        </li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <h3 className="text-sm font-medium">{t('adminScenarios.advisors')}</h3>
                    <ul className="text-sm">
                      {s.advisors.length === 0 ? (
                        <li>{t('adminScenarios.none')}</li>
                      ) : (
                        s.advisors.map((a) => <li key={a.key}><Bdi>{isAr ? a.name_ar || a.name_en : a.name_en}</Bdi></li>)
                      )}
                    </ul>
                  </div>
                </div>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
