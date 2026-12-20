import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { toast } from 'sonner';
import { useAuth } from '@/contexts/AuthContext';
import SEO from '@/components/SEO';
import client from '@/api/client';
import { Badge } from '@/components/ui/badge';
import { Bdi } from '@/components/ui/Bdi';
import { fmtNumber } from '@/lib/formatAdmin';

// Staff page for programs: list, create, edit. Publishing is a super admin action (the server checks too).

interface Item {
  item_type: 'course' | 'simulation';
  course_id: number | null;
  simulation_template_id: number | null;
  required: boolean;
  title?: string;
}

interface Summary {
  id: number;
  slug: string;
  title_en: string;
  title_ar: string;
  status: string;
  item_count: number;
}

interface Detail extends Summary {
  items: Item[];
}

interface Form {
  slug: string;
  title_en: string;
  title_ar: string;
  status: string;
  items: Item[];
}

const BASE = '/programs/admin/programs/';
const EMPTY: Form = { slug: '', title_en: '', title_ar: '', status: 'draft', items: [] };

export default function AdminPrograms() {
  const navigate = useNavigate();
  const { t, i18n } = useTranslation();
  const { user, isLoading } = useAuth();
  const qc = useQueryClient();
  const lang = i18n.language;
  const isAr = lang.startsWith('ar');
  const isAdmin = !!(user?.is_staff || user?.is_superuser);
  const isSuper = !!user?.is_superuser;
  // Static label map: literal keys only, an unknown server value shows as it is.
  const statusLabel = (s: string) => {
    if (s === 'draft') return t('adminPrograms.statusDraft');
    if (s === 'published') return t('adminPrograms.statusPublished');
    if (s === 'archived') return t('adminPrograms.statusArchived');
    return s;
  };
  const [editing, setEditing] = useState<number | 'new' | null>(null);
  const [form, setForm] = useState<Form>(EMPTY);

  const list = useQuery({
    queryKey: ['admin-programs'],
    queryFn: async () => (await client.get<{ count: number; results: Summary[] }>(BASE)).data,
    enabled: isAdmin,
  });

  const fail = (err: unknown) => {
    const d = (err as { response?: { data?: { detail?: string; code?: string } } })?.response?.data;
    toast.error(d?.detail || d?.code || t('adminPrograms.failed'));
  };

  const open = async (id: number) => {
    try {
      const d = (await client.get<Detail>(`${BASE}${id}/`)).data;
      setForm({ slug: d.slug, title_en: d.title_en, title_ar: d.title_ar, status: d.status, items: d.items });
      setEditing(id);
    } catch (e) {
      fail(e);
    }
  };

  const save = useMutation({
    mutationFn: async () => {
      const items = form.items.map((i) => ({
        item_type: i.item_type,
        required: i.required,
        ...(i.item_type === 'course' ? { course_id: i.course_id } : { simulation_template_id: i.simulation_template_id }),
      }));
      const body = { title_en: form.title_en, title_ar: form.title_ar, status: form.status, items };
      return editing === 'new'
        ? client.post(BASE, { ...body, slug: form.slug })
        : client.patch(`${BASE}${editing}/`, body);
    },
    onSuccess: () => {
      toast.success(t('adminPrograms.saved'));
      setEditing(null);
      qc.invalidateQueries({ queryKey: ['admin-programs'] });
    },
    onError: fail,
  });

  if (isLoading) return null;
  if (!isAdmin) {
    navigate('/');
    return null;
  }

  const rows = list.data?.results ?? [];
  const setItem = (n: number, patch: Partial<Item>) =>
    setForm({ ...form, items: form.items.map((it, k) => (k === n ? { ...it, ...patch } : it)) });
  const statusOptions = isSuper ? ['draft', 'published', 'archived'] : ['draft', 'archived'];

  return (
    <div className="container mx-auto px-4 py-8" dir={isAr ? 'rtl' : 'ltr'}>
      <SEO title={t('adminPrograms.title')} description={t('adminPrograms.seoDescription')} url="/admin/programs" />
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">{t('adminPrograms.title')}</h1>
        <button
          type="button"
          className="rounded bg-teal-700 px-3 py-2 text-white"
          onClick={() => {
            setForm(EMPTY);
            setEditing('new');
          }}
        >
          {t('adminPrograms.newProgram')}
        </button>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <section aria-label={t('adminPrograms.title')}>
          {list.isLoading ? (
            <p>{t('adminPrograms.loading')}</p>
          ) : rows.length === 0 ? (
            <p>{t('adminPrograms.empty')}</p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b">
                  <th className="text-start py-2">{t('adminPrograms.colTitle')}</th>
                  <th className="text-start py-2">{t('adminPrograms.colStatus')}</th>
                  <th className="text-start py-2">{t('adminPrograms.colItems')}</th>
                  <th className="text-start py-2"><span className="sr-only">{t('adminPrograms.deckSettings')}</span></th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.id} className="border-b">
                    <td className="py-2">
                      <button type="button" className="text-teal-700 underline" onClick={() => open(r.id)}>
                        <Bdi>{isAr && r.title_ar ? r.title_ar : r.title_en}</Bdi>
                      </button>
                    </td>
                    <td className="py-2">
                      <Badge variant="outline">{statusLabel(r.status)}</Badge>
                    </td>
                    <td className="py-2">{fmtNumber(r.item_count, lang)}</td>
                    <td className="py-2">
                      <Link to={`/admin/programs/${r.id}/deck-settings`} className="text-teal-700 underline">
                        {t('adminPrograms.deckSettings')}
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>

        {editing !== null && (
          <section aria-label={t('adminPrograms.form')} className="space-y-3">
            {editing === 'new' && (
              <label className="block text-sm">
                {t('adminPrograms.slug')}
                <input
                  className="mt-1 w-full rounded border px-2 py-1"
                  dir="ltr"
                  value={form.slug}
                  onChange={(e) => setForm({ ...form, slug: e.target.value })}
                />
              </label>
            )}
            <label className="block text-sm">
              {t('adminPrograms.titleEn')}
              <input
                className="mt-1 w-full rounded border px-2 py-1"
                dir="ltr"
                value={form.title_en}
                onChange={(e) => setForm({ ...form, title_en: e.target.value })}
              />
            </label>
            <label className="block text-sm">
              {t('adminPrograms.titleAr')}
              <input
                className="mt-1 w-full rounded border px-2 py-1"
                dir="rtl"
                value={form.title_ar}
                onChange={(e) => setForm({ ...form, title_ar: e.target.value })}
              />
            </label>
            <label className="block text-sm">
              {t('adminPrograms.status')}
              <select
                className="mt-1 w-full rounded border px-2 py-1"
                value={form.status}
                onChange={(e) => setForm({ ...form, status: e.target.value })}
              >
                {(statusOptions.includes(form.status) ? statusOptions : [form.status, ...statusOptions]).map((s) => (
                  <option key={s} value={s} disabled={s === 'published' && !isSuper}>
                    {statusLabel(s)}
                  </option>
                ))}
              </select>
              {!isSuper && (
                <span className="block text-xs text-gray-500">
                  {t('adminPrograms.superOnly')}
                </span>
              )}
            </label>

            <fieldset className="space-y-2">
              <legend className="text-sm font-medium">{t('adminPrograms.items')}</legend>
              {form.items.map((it, n) => (
                <div key={n} className="flex items-center gap-2">
                  <select
                    aria-label={t('adminPrograms.itemType')}
                    className="rounded border px-2 py-1"
                    value={it.item_type}
                    onChange={(e) =>
                      setItem(n, {
                        item_type: e.target.value as Item['item_type'],
                        course_id: null,
                        simulation_template_id: null,
                      })
                    }
                  >
                    <option value="course">{t('adminPrograms.course')}</option>
                    <option value="simulation">{t('adminPrograms.simulation')}</option>
                  </select>
                  <input
                    aria-label={t('adminPrograms.itemId')}
                    type="number"
                    dir="ltr"
                    className="w-28 rounded border px-2 py-1"
                    value={(it.item_type === 'course' ? it.course_id : it.simulation_template_id) ?? ''}
                    onChange={(e) => {
                      const v = e.target.value === '' ? null : Number(e.target.value);
                      setItem(n, it.item_type === 'course' ? { course_id: v } : { simulation_template_id: v });
                    }}
                  />
                  {it.title && <span className="text-xs text-gray-500"><Bdi>{it.title}</Bdi></span>}
                  <button
                    type="button"
                    className="ms-auto text-red-700 underline"
                    aria-label={t('adminPrograms.removeAria', { n: fmtNumber(n + 1, lang) })}
                    onClick={() => setForm({ ...form, items: form.items.filter((_, k) => k !== n) })}
                  >
                    {t('adminPrograms.remove')}
                  </button>
                </div>
              ))}
              <button
                type="button"
                className="text-teal-700 underline"
                onClick={() =>
                  setForm({
                    ...form,
                    items: [...form.items, { item_type: 'course', course_id: null, simulation_template_id: null, required: true }],
                  })
                }
              >
                {t('adminPrograms.addItem')}
              </button>
            </fieldset>

            <div className="flex gap-2">
              <button
                type="button"
                className="rounded bg-teal-700 px-3 py-2 text-white disabled:opacity-50"
                disabled={save.isPending}
                onClick={() => save.mutate()}
              >
                {t('adminPrograms.save')}
              </button>
              <button type="button" className="rounded border px-3 py-2" onClick={() => setEditing(null)}>
                {t('adminPrograms.cancel')}
              </button>
            </div>
          </section>
        )}
      </div>
    </div>
  );
}
