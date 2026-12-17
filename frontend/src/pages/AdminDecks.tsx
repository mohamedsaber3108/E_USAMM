import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import { pageDir } from '@/lib/pageDir';
import { adminDecksApi, type AdminDeckFilters, type AdminDeckRow } from '@/api/decks';
import e6En from '@/i18n/modules/e6.en.json';
import e6Ar from '@/i18n/modules/e6.ar.json';

// E6 (P21-A8-T1). The server decides access: 403 for non-staff, 404 while DECKS_ENABLED is off.
// AI decks are published only through the approve route; other decks through a status change.
// shortcut: strings come from the e6 side files because the side-file loader (AR2) is not merged; switch to t('e6.*') then.

const httpStatus = (e: unknown) => (e as { response?: { status?: number } } | null)?.response?.status;
const field = 'rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-sm';
const btn = 'px-2 py-1 text-sm rounded-md border border-teal-700 text-teal-700 hover:bg-teal-50 dark:hover:bg-gray-800 disabled:opacity-50';

export default function AdminDecks() {
  const { i18n } = useTranslation();
  const ar = i18n.language === 'ar';
  const s = (ar ? e6Ar : e6En).e6;
  const qc = useQueryClient();
  const [status, setStatus] = useState<'' | 'draft' | 'published'>('');
  const [text, setText] = useState('');
  const [aiOnly, setAiOnly] = useState(false);
  const [error, setError] = useState('');

  const filters: AdminDeckFilters = {};
  if (status) filters.status = status;
  if (text.trim()) filters.q = text.trim();
  if (aiOnly) filters.ai_generated = '1';

  const q = useQuery({
    queryKey: ['admin-decks', filters],
    queryFn: async () => (await adminDecksApi.list(filters)).data,
    retry: false,
  });

  const act = useMutation({
    mutationFn: (v: { row: AdminDeckRow; kind: 'approve' | 'publish' | 'unpublish' }) =>
      v.kind === 'approve'
        ? adminDecksApi.approve(v.row.id)
        : adminDecksApi.setStatus(v.row.id, v.kind === 'publish' ? 'published' : 'draft'),
    onSuccess: () => { setError(''); qc.invalidateQueries({ queryKey: ['admin-decks'] }); },
    onError: (e) => {
      const code = (e as { response?: { data?: { code?: string } } } | null)?.response?.data?.code;
      const known = code ? (s as Record<string, string>)[`err_${code}`] : undefined;
      setError(known ?? s.actionError);
    },
  });

  const st = httpStatus(q.error);
  const rows = q.data ?? [];

  return (
    <div className="container mx-auto px-4 py-8" dir={pageDir(i18n.language)} data-testid="e6-page">
      <SEO title={s.title} description={s.title} url="/admin/decks" />
      <h1 className="text-2xl font-bold mb-2">{s.title}</h1>
      <p className="text-sm mb-4">{s.hint}</p>

      <div className="flex flex-wrap items-center gap-3 mb-4">
        <input aria-label={s.search} placeholder={s.search} className={field} value={text} onChange={(e) => setText(e.target.value)} />
        <select aria-label={s.colStatus} className={field} value={status} onChange={(e) => setStatus(e.target.value as typeof status)}>
          <option value="">{s.statusAll}</option>
          <option value="draft">{s.draft}</option>
          <option value="published">{s.published}</option>
        </select>
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={aiOnly} onChange={(e) => setAiOnly(e.target.checked)} />
          {s.aiOnly}
        </label>
      </div>

      {error && <p role="alert" className="text-sm text-red-600 mb-2" data-testid="e6-error">{error}</p>}

      {q.isLoading ? (
        <p>{s.loading}</p>
      ) : st === 404 ? (
        <p data-testid="e6-off">{s.notOn}</p>
      ) : st === 403 || st === 401 ? (
        <p data-testid="e6-denied">{s.noAccess}</p>
      ) : q.error ? (
        <p role="alert" className="text-red-600">{s.loadError}</p>
      ) : rows.length === 0 ? (
        <p data-testid="e6-empty">{s.empty}</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-start" data-testid="e6-table">
            <thead>
              <tr className="border-b text-start">
                <th className="p-2 text-start">{s.colTitle}</th>
                <th className="p-2 text-start">{s.colProgram}</th>
                <th className="p-2 text-start">{s.colCards}</th>
                <th className="p-2 text-start">{s.colStatus}</th>
                <th className="p-2 text-start">{s.colActions}</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => {
                const needsApproval = r.ai_generated && r.status === 'draft';
                return (
                  <tr key={r.id} className="border-b" data-testid={`e6-row-${r.id}`}>
                    <td className="p-2">
                      {(ar && r.title_ar) || r.title}
                      {r.ai_generated && <span className="ms-2 rounded bg-gray-200 dark:bg-gray-700 px-1.5 py-0.5 text-xs">{s.ai}</span>}
                    </td>
                    <td className="p-2">{(ar && r.program_title_ar) || r.program_title || s.noProgram}</td>
                    <td className="p-2" dir="ltr">{r.card_count}</td>
                    <td className="p-2">{r.status === 'published' ? s.published : s.draft}</td>
                    <td className="p-2 flex flex-wrap gap-2">
                      {needsApproval ? (
                        <button type="button" className={btn} disabled={act.isPending || r.card_count === 0}
                          title={r.card_count === 0 ? s.approveNeedsCards : undefined}
                          onClick={() => act.mutate({ row: r, kind: 'approve' })} data-testid={`e6-approve-${r.id}`}>{s.approve}</button>
                      ) : (
                        // An AI deck is published only by Approve, so Publish is hidden for it. Unpublish shows for every published deck.
                        (!r.ai_generated || r.status === 'published') && (
                          <button type="button" className={btn} disabled={act.isPending || (r.status === 'draft' && r.card_count === 0)}
                            title={r.status === 'draft' && r.card_count === 0 ? s.approveNeedsCards : undefined}
                            onClick={() => act.mutate({ row: r, kind: r.status === 'draft' ? 'publish' : 'unpublish' })}
                            data-testid={`e6-toggle-${r.id}`}>{r.status === 'draft' ? s.publish : s.unpublish}</button>
                        )
                      )}
                      {needsApproval && r.card_count === 0 && (
                        <span className="text-xs text-gray-600 dark:text-gray-300" data-testid={`e6-hint-${r.id}`}>{s.approveNeedsCards}</span>
                      )}
                      <Link to={`/present/${r.id}`} className="text-teal-700 underline">{s.present}</Link>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
