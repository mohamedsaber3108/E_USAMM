import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import { useAuth } from '@/contexts/AuthContext';
import SEO from '@/components/SEO';
import client from '@/api/client';
import { Badge } from '@/components/ui/badge';

// Staff view of the Daily Challenge: what the next 7 days show, and an override for one day.
// Every override needs a reason and is written to the audit log by the server.

interface Day {
  date: string;
  scenario: string;
  seed: number;
  difficulty: string;
  stored: boolean;
}

interface Data {
  enabled: boolean;
  days: Day[];
  scenarios: string[];
  difficulties: string[];
}

const URL = '/simulations/admin/daily/';

export default function AdminSimulationDaily() {
  const navigate = useNavigate();
  const { i18n } = useTranslation();
  const { user, isLoading } = useAuth();
  const qc = useQueryClient();
  const isAr = i18n.language === 'ar';
  const isAdmin = !!(user?.is_staff || user?.is_superuser);
  const tx = (en: string, ar: string) => (isAr ? ar : en);

  const [editing, setEditing] = useState<string | null>(null);
  const [scenario, setScenario] = useState('');
  const [difficulty, setDifficulty] = useState('standard');
  const [reason, setReason] = useState('');

  const list = useQuery({
    queryKey: ['admin-sim-daily'],
    queryFn: async () => (await client.get<Data>(URL)).data,
    enabled: isAdmin,
  });

  const save = useMutation({
    mutationFn: (date: string) => client.post(URL, { date, scenario, difficulty, reason }),
    onSuccess: () => {
      toast.success(tx('Saved', 'تم الحفظ'));
      setEditing(null);
      setReason('');
      qc.invalidateQueries({ queryKey: ['admin-sim-daily'] });
    },
    onError: (err: unknown) => {
      const d = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      toast.error(d ? `${tx('Check this field', 'راجع هذا الحقل')}: ${d}` : tx('The action failed', 'فشل الإجراء'));
    },
  });

  if (isLoading) return null;
  if (!isAdmin) {
    navigate('/');
    return null;
  }

  const data = list.data;
  const start = (d: Day) => {
    setEditing(d.date);
    setScenario(d.scenario);
    setDifficulty(d.difficulty);
    setReason('');
  };

  return (
    <div className="container mx-auto px-4 py-8" dir={isAr ? 'rtl' : 'ltr'}>
      <SEO title={tx('Daily Challenge', 'التحدي اليومي')} description="Daily Challenge pick" url="/admin/simulations/daily" />
      <h1 className="text-2xl font-bold mb-1">{tx('Daily Challenge', 'التحدي اليومي')}</h1>
      <p className="text-sm text-gray-500 mb-2">
        {tx(
          'The pick for today and the next 6 days. An override needs a reason and is saved in the audit log.',
          'اختيار اليوم والأيام الستة التالية. التعديل يحتاج سببا ويُسجل في سجل التدقيق.',
        )}
      </p>
      {data && (
        <p className="text-sm mb-6" data-testid="daily-flag">
          {data.enabled
            ? tx('Learners can see it now.', 'يراه المتعلمون الآن.')
            : tx('Learners cannot see it yet: the switch is off.', 'لا يراه المتعلمون بعد: المفتاح مغلق.')}
        </p>
      )}

      {list.isLoading ? (
        <p>{tx('Loading...', 'جاري التحميل...')}</p>
      ) : list.isError || !data ? (
        <p role="alert">{tx('Could not load the picks', 'تعذر تحميل الاختيارات')}</p>
      ) : (
        <ul className="space-y-3">
          {data.days.map((d) => (
            <li key={d.date} className="rounded border p-4">
              <div className="flex flex-wrap items-center gap-3">
                <span className="font-semibold" dir="ltr">{d.date}</span>
                <span dir="ltr">{d.scenario}</span>
                <Badge variant="outline">{d.difficulty}</Badge>
                <span className="text-sm text-gray-500">{tx('Seed', 'البذرة')}: <bdi dir="ltr">{d.seed}</bdi></span>
                {d.stored && <Badge variant="outline">{tx('Fixed', 'مثبّت')}</Badge>}
                <button type="button" className="ms-auto rounded border px-3 py-1" onClick={() => start(d)}>
                  {tx('Override', 'تعديل')}
                </button>
              </div>
              {editing === d.date && (
                <form
                  className="mt-3 grid gap-3 md:grid-cols-3"
                  onSubmit={(e) => {
                    e.preventDefault();
                    save.mutate(d.date);
                  }}
                >
                  <label className="text-sm">
                    {tx('Scenario', 'السيناريو')}
                    <select className="mt-1 w-full rounded border p-2" value={scenario} onChange={(e) => setScenario(e.target.value)}>
                      {data.scenarios.map((s) => <option key={s} value={s}>{s}</option>)}
                    </select>
                  </label>
                  <label className="text-sm">
                    {tx('Difficulty', 'الصعوبة')}
                    <select className="mt-1 w-full rounded border p-2" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
                      {data.difficulties.map((s) => <option key={s} value={s}>{s}</option>)}
                    </select>
                  </label>
                  <label className="text-sm">
                    {tx('Reason', 'السبب')}
                    <input className="mt-1 w-full rounded border p-2" maxLength={300} value={reason} onChange={(e) => setReason(e.target.value)} />
                  </label>
                  <div className="md:col-span-3 flex gap-2">
                    <button type="submit" className="rounded bg-teal-700 px-3 py-1 text-white disabled:opacity-50" disabled={save.isPending || !reason.trim()}>
                      {tx('Save override', 'حفظ التعديل')}
                    </button>
                    <button type="button" className="rounded border px-3 py-1" onClick={() => setEditing(null)}>
                      {tx('Cancel', 'إلغاء')}
                    </button>
                  </div>
                </form>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
