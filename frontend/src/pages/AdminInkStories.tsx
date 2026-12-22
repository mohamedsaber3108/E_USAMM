import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import SEO from '@/components/SEO';
import { BookOpen } from 'lucide-react';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton } from '@/components/admin/AdminShared';
import { httpStatus } from '@/hooks/useProgramsEnabled';
import { inkApi, inkErrorCode } from '@/features/ink/inkApi';

/** P27-09: staff import a compiled ink story as a draft and publish it. Shows a notice while the flag is off (404). */
export default function AdminInkStories() {
  const { t } = useTranslation();
  const { isLoading: authLoading, isAdmin } = useAdminGuard();
  const qc = useQueryClient();
  const [title, setTitle] = useState('');
  const [json, setJson] = useState('');
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);

  const list = useQuery({
    queryKey: ['admin-ink-stories'],
    queryFn: async () => (await inkApi.adminList()).data,
    enabled: !!isAdmin,
    retry: (count, err) => httpStatus(err) !== 404 && count < 2,
  });

  const importMut = useMutation({
    mutationFn: () => inkApi.adminImport(title.trim(), json),
    onSuccess: () => {
      setTitle('');
      setJson('');
      setMessage({ ok: true, text: t('adminInkStory.imported') });
      qc.invalidateQueries({ queryKey: ['admin-ink-stories'] });
    },
    onError: (err) => {
      const code = inkErrorCode(err);
      const text =
        code === 'title_required' ? t('adminInkStory.errors.title_required')
        : code === 'bad_json' ? t('adminInkStory.errors.bad_json')
        : code === 'not_ink' ? t('adminInkStory.errors.not_ink')
        : code === 'too_large' ? t('adminInkStory.errors.too_large')
        : t('adminInkStory.error');
      setMessage({ ok: false, text });
    },
  });

  const publishMut = useMutation({
    mutationFn: (id: number) => inkApi.adminPublish(id),
    onSuccess: () => {
      setMessage({ ok: true, text: t('adminInkStory.publishedOk') });
      qc.invalidateQueries({ queryKey: ['admin-ink-stories'] });
    },
    onError: () => setMessage({ ok: false, text: t('adminInkStory.error') }),
  });

  const onFile = async (file: File | undefined) => {
    if (file) setJson(await file.text());
  };

  if (authLoading) return <AdminLoadingSkeleton />;
  if (!isAdmin) return null;

  if (httpStatus(list.error) === 404) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center px-4">
        <div className="text-center max-w-md" role="status">
          <h1 className="text-xl font-semibold">{t('adminInkStory.unavailableTitle')}</h1>
          <p className="text-sm text-muted-foreground mt-2">{t('adminInkStory.unavailableBody')}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-6 space-y-6 text-start">
      <SEO title={t('adminInkStory.title')} />
      <AdminPageHeader icon={BookOpen} title={t('adminInkStory.title')} subtitle={t('adminInkStory.subtitle')} />

      <form
        className="space-y-3"
        onSubmit={(e) => {
          e.preventDefault();
          importMut.mutate();
        }}
      >
        <div>
          <label htmlFor="ink-title" className="font-medium block">{t('adminInkStory.titleLabel')}</label>
          <input id="ink-title" className="w-full rounded-md border bg-background p-2" maxLength={200}
            value={title} onChange={(e) => setTitle(e.target.value)} />
        </div>
        <div>
          <label htmlFor="ink-json" className="font-medium block">{t('adminInkStory.jsonLabel')}</label>
          <p className="text-xs text-muted-foreground">{t('adminInkStory.jsonHelp')}</p>
          <textarea id="ink-json" dir="ltr" className="w-full rounded-md border bg-background p-2 min-h-[160px] font-mono text-sm"
            value={json} onChange={(e) => setJson(e.target.value)} />
          <input type="file" accept=".json,application/json" aria-label={t('adminInkStory.chooseFile')}
            onChange={(e) => onFile(e.target.files?.[0])} />
        </div>
        <button type="submit" disabled={importMut.isPending || !title.trim() || !json.trim()}
          className="rounded-md bg-primary px-4 py-2 text-primary-foreground disabled:opacity-50">
          {t('adminInkStory.import')}
        </button>
        {message && (
          <p role={message.ok ? 'status' : 'alert'} className={message.ok ? 'text-sm' : 'text-sm text-destructive'}>{message.text}</p>
        )}
      </form>

      {list.isLoading ? (
        <AdminLoadingSkeleton />
      ) : (list.data ?? []).length === 0 ? (
        <p className="text-sm text-muted-foreground">{t('adminInkStory.empty')}</p>
      ) : (
        <ul className="divide-y rounded-md border">
          {(list.data ?? []).map((s) => (
            <li key={s.id} className="flex items-center justify-between gap-3 p-3">
              <span className="font-medium">{s.title}</span>
              <span className="flex items-center gap-3">
                <span className="text-sm text-muted-foreground">{s.status === 'draft' ? t('adminInkStory.draft') : t('adminInkStory.published')}</span>
                {s.status === 'draft' ? (
                  <button type="button" className="rounded-md border px-3 py-1 text-sm" disabled={publishMut.isPending}
                    onClick={() => publishMut.mutate(s.id)}>
                    {t('adminInkStory.publish')}
                  </button>
                ) : (
                  <Link className="text-sm underline" to={`/stories/${s.id}`}>{t('adminInkStory.open')}</Link>
                )}
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
