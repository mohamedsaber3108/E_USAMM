import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate, Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import { useAuth } from '@/contexts/AuthContext';
import SEO from '@/components/SEO';
import client from '@/api/client';
import { Badge } from '@/components/ui/badge';
import { Bdi } from '@/components/ui/Bdi';
import { fmtNumber } from '@/lib/formatAdmin';

// Staff page for the Masar controls of each cohort (P22-A4). The server enforces them only while the
// module flag masar.programs is on (Feature flags page); with it off, Masar answers as before.

interface Settings {
  masar_enabled: boolean;
  guide_enabled: boolean;
  tutor_enabled: boolean;
  coach_enabled: boolean;
  proactive_nudges: boolean;
  staff_assistant_enabled: boolean;
  tutor_max_hint_level: number;
  daily_message_cap: number | null;
}

interface Row extends Settings {
  cohort_id: number;
  cohort_name: string;
  cohort_status: string;
  program_title_en: string;
  program_title_ar: string;
  configured: boolean;
}

const BASE = '/programs/admin/masar-settings/';

const SWITCH_KEYS: (keyof Settings)[] = [
  'masar_enabled',
  'guide_enabled',
  'tutor_enabled',
  'coach_enabled',
  'proactive_nudges',
  'staff_assistant_enabled',
];

export default function AdminMasarSettings() {
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();
  const { user, isLoading } = useAuth();
  const qc = useQueryClient();
  const isAr = i18n.language === 'ar';
  const lang = i18n.language;
  const isAdmin = !!(user?.is_staff || user?.is_superuser);
  const switchLabel = (k: keyof Settings) => {
    if (k === 'masar_enabled') return t('adminMasarSettings.switches.masar_enabled');
    if (k === 'guide_enabled') return t('adminMasarSettings.switches.guide_enabled');
    if (k === 'tutor_enabled') return t('adminMasarSettings.switches.tutor_enabled');
    if (k === 'coach_enabled') return t('adminMasarSettings.switches.coach_enabled');
    if (k === 'proactive_nudges') return t('adminMasarSettings.switches.proactive_nudges');
    return t('adminMasarSettings.switches.staff_assistant_enabled');
  };
  const [editing, setEditing] = useState<Row | null>(null);
  const [form, setForm] = useState<Settings | null>(null);
  const [cap, setCap] = useState('');

  const list = useQuery({
    queryKey: ['admin-masar-settings'],
    queryFn: async () => (await client.get<{ count: number; results: Row[] }>(BASE)).data,
    enabled: isAdmin,
  });

  const fail = (err: unknown) => {
    const d = (err as { response?: { data?: { detail?: string; code?: string } } })?.response?.data;
    toast.error(d?.detail || d?.code || t('adminMasarSettings.failed'));
  };

  const open = (row: Row) => {
    setEditing(row);
    setForm({
      masar_enabled: row.masar_enabled,
      guide_enabled: row.guide_enabled,
      tutor_enabled: row.tutor_enabled,
      coach_enabled: row.coach_enabled,
      proactive_nudges: row.proactive_nudges,
      staff_assistant_enabled: row.staff_assistant_enabled,
      tutor_max_hint_level: row.tutor_max_hint_level,
      daily_message_cap: row.daily_message_cap,
    });
    setCap(row.daily_message_cap === null ? '' : String(row.daily_message_cap));
  };

  const capValue = cap.trim() === '' ? null : Number(cap);
  const capValid = capValue === null || (Number.isInteger(capValue) && capValue >= 1 && capValue <= 1000);

  const save = useMutation({
    mutationFn: async () =>
      client.patch(`${BASE}${editing!.cohort_id}/`, { ...form, daily_message_cap: capValue }),
    onSuccess: () => {
      toast.success(t('adminMasarSettings.saved'));
      setEditing(null);
      qc.invalidateQueries({ queryKey: ['admin-masar-settings'] });
    },
    onError: fail,
  });

  if (isLoading) return null;
  if (!isAdmin) {
    navigate('/');
    return null;
  }

  const rows = list.data?.results ?? [];
  const notFound = (list.error as { response?: { status?: number } } | null)?.response?.status === 404;

  return (
    <div className="container mx-auto px-4 py-8" dir={isAr ? 'rtl' : 'ltr'}>
      <SEO title={t('adminMasarSettings.title')} description={t('adminMasarSettings.seoDescription')} url="/admin/programs/masar" />
      <div className="flex items-center justify-between mb-2">
        <h1 className="text-2xl font-bold">{t('adminMasarSettings.title')}</h1>
        <Link to="/admin/programs" className="text-teal-700 underline">
          {t('adminMasarSettings.back')}
        </Link>
      </div>
      <p className="mb-6 text-sm text-gray-600">{t('adminMasarSettings.intro')}</p>

      <div className="grid gap-6 lg:grid-cols-2">
        <section aria-label={t('adminMasarSettings.cohorts')}>
          {list.isLoading ? (
            <p>{t('adminMasarSettings.loading')}</p>
          ) : notFound ? (
            <p>{t('adminMasarSettings.notOn')}</p>
          ) : rows.length === 0 ? (
            <p>{t('adminMasarSettings.empty')}</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b">
                  <th className="text-start py-2">{t('adminMasarSettings.colProgram')}</th>
                  <th className="text-start py-2">{t('adminMasarSettings.colMasar')}</th>
                  <th className="text-start py-2">{t('adminMasarSettings.colCap')}</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.cohort_id} className="border-b">
                    <td className="py-2">
                      <button type="button" className="text-teal-700 underline" onClick={() => open(r)}>
                        <Bdi>{`${isAr && r.program_title_ar ? r.program_title_ar : r.program_title_en} / ${r.cohort_name}`}</Bdi>
                      </button>
                    </td>
                    <td className="py-2">
                      <Badge variant="outline">
                        {r.masar_enabled ? t('adminMasarSettings.on') : t('adminMasarSettings.off')}
                        {r.configured ? '' : ` (${t('adminMasarSettings.default')})`}
                      </Badge>
                    </td>
                    <td className="py-2">
                      {r.daily_message_cap === null ? t('adminMasarSettings.noLimit') : <Bdi>{fmtNumber(r.daily_message_cap, lang)}</Bdi>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

        {editing && form && (
          <section aria-label={t('adminMasarSettings.settings')} className="space-y-3">
            <h2 className="font-semibold"><Bdi>{editing.cohort_name}</Bdi></h2>
            {SWITCH_KEYS.map((k) => (
              <label key={k} className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={form[k] as boolean}
                  onChange={(e) => setForm({ ...form, [k]: e.target.checked })}
                />
                {switchLabel(k)}
              </label>
            ))}
            <label className="block text-sm">
              {t('adminMasarSettings.strictness')}
              <select
                className="mt-1 w-full rounded border px-2 py-1"
                value={form.tutor_max_hint_level}
                onChange={(e) => setForm({ ...form, tutor_max_hint_level: Number(e.target.value) })}
              >
                <option value={1}>{t('adminMasarSettings.hint1')}</option>
                <option value={2}>{t('adminMasarSettings.hint2')}</option>
                <option value={3}>{t('adminMasarSettings.hint3')}</option>
              </select>
            </label>
            <label className="block text-sm">
              {t('adminMasarSettings.cap')}
              <input
                type="number"
                dir="ltr"
                min={1}
                max={1000}
                className="mt-1 w-full rounded border px-2 py-1"
                value={cap}
                onChange={(e) => setCap(e.target.value)}
              />
              {!capValid && (
                <span role="alert" className="block text-xs text-red-700">
                  {t('adminMasarSettings.capInvalid')}
                </span>
              )}
            </label>
            <div className="flex gap-2">
              <button
                type="button"
                className="rounded bg-teal-700 px-3 py-2 text-white disabled:opacity-50"
                disabled={save.isPending || !capValid}
                onClick={() => save.mutate()}
              >
                {t('adminMasarSettings.save')}
              </button>
              <button type="button" className="rounded border px-3 py-2" onClick={() => setEditing(null)}>
                {t('adminMasarSettings.cancel')}
              </button>
            </div>
          </section>
        )}
      </div>
    </div>
  );
}
