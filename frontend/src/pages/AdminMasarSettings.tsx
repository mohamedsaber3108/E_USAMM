import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate, Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import { useAuth } from '@/contexts/AuthContext';
import SEO from '@/components/SEO';
import client from '@/api/client';
import { Badge } from '@/components/ui/badge';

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

const SWITCHES: { key: keyof Settings; en: string; ar: string }[] = [
  { key: 'masar_enabled', en: 'Masar on', ar: 'تشغيل مسار' },
  { key: 'guide_enabled', en: 'Guide role', ar: 'دور المرشد' },
  { key: 'tutor_enabled', en: 'Tutor role', ar: 'دور المدرّس' },
  { key: 'coach_enabled', en: 'Coach role', ar: 'دور المدرّب' },
  { key: 'proactive_nudges', en: 'Proactive nudges (in the app)', ar: 'تنبيهات استباقية (داخل التطبيق)' },
  { key: 'staff_assistant_enabled', en: 'Staff assistant', ar: 'مساعد الطاقم' },
];

const HINT_LEVELS: [number, string, string][] = [
  [1, 'Level 1: subtle hints only', 'المستوى 1: تلميحات خفيفة فقط'],
  [2, 'Level 2: up to a moderate hint', 'المستوى 2: حتى تلميح متوسط'],
  [3, 'Level 3: up to a strong hint (default)', 'المستوى 3: حتى تلميح قوي (الافتراضي)'],
];

export default function AdminMasarSettings() {
  const navigate = useNavigate();
  const { i18n } = useTranslation();
  const { user, isLoading } = useAuth();
  const qc = useQueryClient();
  const isAr = i18n.language === 'ar';
  const isAdmin = !!(user?.is_staff || user?.is_superuser);
  const tx = (en: string, ar: string) => (isAr ? ar : en);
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
    toast.error(d?.detail || d?.code || tx('The action failed', 'فشل الإجراء'));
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
      toast.success(tx('Saved', 'تم الحفظ'));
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
      <SEO title={tx('Masar in programs', 'مسار في البرامج')} description="Masar settings per cohort" url="/admin/programs/masar" />
      <div className="flex items-center justify-between mb-2">
        <h1 className="text-2xl font-bold">{tx('Masar in programs', 'مسار في البرامج')}</h1>
        <Link to="/admin/programs" className="text-teal-700 underline">
          {tx('Back to programs', 'العودة إلى البرامج')}
        </Link>
      </div>
      <p className="mb-6 text-sm text-gray-600">
        {tx(
          'These limits apply to learners of each cohort only while the module flag masar.programs is on (Feature flags page).',
          'تنطبق هذه الحدود على متعلمي كل دفعة فقط عندما يكون مفتاح الوحدة masar.programs مفعّلًا (صفحة مفاتيح الميزات).',
        )}
      </p>

      <div className="grid gap-6 lg:grid-cols-2">
        <section aria-label={tx('Cohorts', 'الدفعات')}>
          {list.isLoading ? (
            <p>{tx('Loading...', 'جاري التحميل...')}</p>
          ) : notFound ? (
            <p>{tx('Cohorts are not turned on yet.', 'الدفعات غير مفعّلة بعد.')}</p>
          ) : rows.length === 0 ? (
            <p>{tx('No cohorts yet', 'لا توجد دفعات بعد')}</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b">
                  <th className="text-start py-2">{tx('Program / cohort', 'البرنامج / الدفعة')}</th>
                  <th className="text-start py-2">{tx('Masar', 'مسار')}</th>
                  <th className="text-start py-2">{tx('Daily cap', 'الحد اليومي')}</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.cohort_id} className="border-b">
                    <td className="py-2">
                      <button type="button" className="text-teal-700 underline" onClick={() => open(r)}>
                        {(isAr && r.program_title_ar ? r.program_title_ar : r.program_title_en)} / {r.cohort_name}
                      </button>
                    </td>
                    <td className="py-2">
                      <Badge variant="outline">
                        {r.masar_enabled ? tx('On', 'يعمل') : tx('Off', 'متوقف')}
                        {r.configured ? '' : ` (${tx('default', 'افتراضي')})`}
                      </Badge>
                    </td>
                    <td className="py-2">{r.daily_message_cap ?? tx('No limit', 'بلا حد')}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

        {editing && form && (
          <section aria-label={tx('Masar settings', 'إعدادات مسار')} className="space-y-3">
            <h2 className="font-semibold">{editing.cohort_name}</h2>
            {SWITCHES.map((s) => (
              <label key={s.key} className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={form[s.key] as boolean}
                  onChange={(e) => setForm({ ...form, [s.key]: e.target.checked })}
                />
                {tx(s.en, s.ar)}
              </label>
            ))}
            <label className="block text-sm">
              {tx('Tutor strictness (highest hint level)', 'صرامة المدرّس (أعلى مستوى تلميح)')}
              <select
                className="mt-1 w-full rounded border px-2 py-1"
                value={form.tutor_max_hint_level}
                onChange={(e) => setForm({ ...form, tutor_max_hint_level: Number(e.target.value) })}
              >
                {HINT_LEVELS.map(([v, en, ar]) => (
                  <option key={v} value={v}>
                    {tx(en, ar)}
                  </option>
                ))}
              </select>
            </label>
            <label className="block text-sm">
              {tx('Daily message cap per learner (empty = no cohort limit)', 'الحد اليومي للرسائل لكل متعلم (فارغ = بلا حد)')}
              <input
                type="number"
                min={1}
                max={1000}
                className="mt-1 w-full rounded border px-2 py-1"
                value={cap}
                onChange={(e) => setCap(e.target.value)}
              />
              {!capValid && (
                <span role="alert" className="block text-xs text-red-700">
                  {tx('Enter a whole number from 1 to 1000.', 'أدخل عددًا صحيحًا من 1 إلى 1000.')}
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
                {tx('Save', 'حفظ')}
              </button>
              <button type="button" className="rounded border px-3 py-2" onClick={() => setEditing(null)}>
                {tx('Cancel', 'إلغاء')}
              </button>
            </div>
          </section>
        )}
      </div>
    </div>
  );
}
