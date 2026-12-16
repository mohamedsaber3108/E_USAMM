import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { Link, useNavigate } from 'react-router-dom';
import { toast } from 'sonner';
import SEO from '@/components/SEO';
import PeopleImport from '@/components/admin/PeopleImport';
import { useAuth } from '@/contexts/AuthContext';
import { adminApi } from '@/api/admin';

// People import page (P24-A1 T8/T9, WG-4). Staff only. The server answers 404 while
// PEOPLE_IMPORT_ENABLED is off. The page reuses the import screen (paste or file, preview,
// dry run, commit) and adds the list of imports still inside their 24 hour undo window.
// Only the invite action sends email, and only through the outbox. No raw rows are kept here.

const KEY = ['admin-people-import-undoable'];
const statusOf = (e: unknown) => (e as { response?: { status?: number } } | null)?.response?.status;

export default function AdminPeopleImport() {
  const { t, i18n } = useTranslation();
  const { user } = useAuth();
  const navigate = useNavigate();
  const qc = useQueryClient();
  const list = useQuery({ queryKey: KEY, queryFn: async () => (await adminApi.peopleImport.undoable()).data.results, retry: false });
  const undo = useMutation({
    mutationFn: async (id: number) => (await adminApi.peopleImport.undo(id)).data,
    onSuccess: () => toast.success(t('peopleImport.page.undone')),
    onError: () => toast.error(t('peopleImport.error.generic')),
    onSettled: () => qc.invalidateQueries({ queryKey: KEY }),
  });

  const status = statusOf(list.error);
  const when = (iso: string | null) => (iso ? new Date(iso).toLocaleString(i18n.language) : '-');

  let body;
  if (status === 404) body = <p>{t('peopleImport.page.off')}</p>;
  else if (status === 403 || status === 401) body = <p>{t('peopleImport.page.forbidden')}</p>;
  else {
    body = (
      <>
        <PeopleImport
          canGrant={!!user?.is_superuser}
          onClose={() => navigate('/admin/users')}
          onChanged={() => qc.invalidateQueries({ queryKey: KEY })}
        />
        <section aria-labelledby="people-import-undo-title" data-testid="people-import-undo-list">
          <h2 id="people-import-undo-title" className="text-lg font-semibold mb-2">{t('peopleImport.page.undoTitle')}</h2>
          {list.isLoading && <p>{t('peopleImport.page.undoLoading')}</p>}
          {list.isError && <p role="alert">{t('peopleImport.page.undoLoadError')}</p>}
          {list.data && list.data.length === 0 && <p>{t('peopleImport.page.undoEmpty')}</p>}
          {list.data && list.data.length > 0 && (
            <ul className="space-y-2">
              {list.data.map((b) => (
                <li key={b.id} className="flex flex-wrap items-center gap-3 text-sm">
                  <span>{t('peopleImport.page.undoRow', { id: b.id, people: Number(b.counts.total ?? 0), until: when(b.undo_deadline) })}</span>
                  <button
                    type="button"
                    className="rounded-md border border-gray-300 dark:border-gray-600 px-3 py-2 text-sm font-medium disabled:opacity-50"
                    disabled={undo.isPending}
                    onClick={() => undo.mutate(b.id)}
                  >
                    {t('peopleImport.page.undoButton', { id: b.id })}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </section>
      </>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8" dir={i18n.dir()}>
      <SEO title={t('peopleImport.page.title')} description={t('peopleImport.page.title')} url="/admin/people-import" />
      <h1 className="text-2xl font-bold">{t('peopleImport.page.title')}</h1>
      <p className="text-sm text-muted-foreground mb-4">{t('peopleImport.page.subtitle')}</p>
      {body}
      <p className="mt-4"><Link to="/admin/users" className="underline">{t('peopleImport.page.usersLink')}</Link></p>
    </div>
  );
}
