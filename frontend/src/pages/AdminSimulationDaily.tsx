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
  const { t, i18n } = useTranslation();
  const { user, isLoading } = useAuth();
  const qc = useQueryClient();
  const isAr = i18n.language === 'ar';
  const lang = i18n.language;
  const isAdmin = !!(user?.is_staff || user?.is_superuser);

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
      toast.success(t('adminSimulationDaily.saved'));
      setEditing(null);
      setReason('');
      qc.invalidateQueries({ queryKey: ['admin-sim-daily'] });
    },
    onError: (err: unknown) => {
      const d = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail;
      toast.error(d ? `${t('adminSimulationDaily.checkField')}: ${d}` : t('adminSimulationDaily.failed'));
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
  // Unknown levels from the server show as they are.
  const level = (v: string) => {
    if (v === 'easy') return t('adminSimulationDaily.levels.easy');
    if (v === 'standard') return t('adminSimulationDaily.levels.standard');
    if (v === 'hard') return t('adminSimulationDaily.levels.hard');
    return v;
  };

  return (
    <div className="container mx-auto px-4 py-8" dir={isAr ? 'rtl' : 'ltr'}>
      <SEO title={t('adminSimulationDaily.title')} description={t('adminSimulationDaily.seoDescription')} url="/admin/simulations/daily" />
      <h1 className="text-2xl font-bold mb-1">{t('adminSimulationDaily.title')}</h1>
      <p className="text-sm text-gray-500 mb-2">{t('adminSimulationDaily.subtitle')}</p>
      {data && (
        <p className="text-sm mb-6" data-testid="daily-flag">
          {data.enabled ? t('adminSimulationDaily.flagOn') : t('adminSimulationDaily.flagOff')}
        </p>
      )}

      {list.isLoading ? (
        <p>{t('adminSimulationDaily.loading')}</p>
      ) : list.isError || !data ? (
        <p role="alert">{t('adminSimulationDaily.loadError')}</p>
      ) : (
        <ul className="space-y-3">
          {data.days.map((d) => (
            <li key={d.date} className="rounded border p-4">
              <div className="flex flex-wrap items-center gap-3">
                <Bdi className="font-semibold" dir="ltr">{d.date}</Bdi>
                <Bdi dir="ltr">{d.scenario}</Bdi>
                <Badge variant="outline">{level(d.difficulty)}</Badge>
                <span className="text-sm text-gray-500">{t('adminSimulationDaily.seed')}: <Bdi dir="ltr">{fmtNumber(d.seed, lang, { useGrouping: false })}</Bdi></span>
                {d.stored && <Badge variant="outline">{t('adminSimulationDaily.fixed')}</Badge>}
                <button
                  type="button"
                  className="ms-auto rounded border px-3 py-1"
                  aria-label={t('adminSimulationDaily.overrideAria', { date: d.date })}
                  onClick={() => start(d)}
                >
                  {t('adminSimulationDaily.override')}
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
                    {t('adminSimulationDaily.scenario')}
                    <select className="mt-1 w-full rounded border p-2" dir="ltr" value={scenario} onChange={(e) => setScenario(e.target.value)}>
                      {data.scenarios.map((s) => <option key={s} value={s}>{s}</option>)}
                    </select>
                  </label>
                  <label className="text-sm">
                    {t('adminSimulationDaily.difficulty')}
                    <select className="mt-1 w-full rounded border p-2" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
                      {data.difficulties.map((s) => <option key={s} value={s}>{level(s)}</option>)}
                    </select>
                  </label>
                  <label className="text-sm">
                    {t('adminSimulationDaily.reason')}
                    <input className="mt-1 w-full rounded border p-2" dir="auto" maxLength={300} value={reason} onChange={(e) => setReason(e.target.value)} />
                  </label>
                  <div className="md:col-span-3 flex gap-2">
                    <button type="submit" className="rounded bg-teal-700 px-3 py-1 text-white disabled:opacity-50" disabled={save.isPending || !reason.trim()}>
                      {t('adminSimulationDaily.save')}
                    </button>
                    <button type="button" className="rounded border px-3 py-1" onClick={() => setEditing(null)}>
                      {t('adminSimulationDaily.cancel')}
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
