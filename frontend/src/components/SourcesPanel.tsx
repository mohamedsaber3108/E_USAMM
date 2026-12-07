import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import client from '@/api/client';

interface Citation {
  id: number;
  source_title: string;
  source_title_ar?: string;
  source_type: string;
  source_url?: string;
  page_or_section?: string;
  quote?: string;
}

/** Learner sources for a card or course (P15-S2-T04). The server decides what text may show. */
export default function SourcesPanel({ contentType, objectId }: { contentType: 'card' | 'course'; objectId: number }) {
  const { t, i18n } = useTranslation();
  const { data } = useQuery({
    queryKey: ['sources-panel', contentType, objectId],
    queryFn: async () => {
      const res = await client.get('/knowledge/citations/for-content/', {
        params: { content_type: contentType, object_id: objectId },
      });
      const rows = res.data?.results ?? res.data;
      return Array.isArray(rows) ? (rows as Citation[]) : [];
    },
    enabled: !!objectId,
    staleTime: 60000,
    retry: false,
  });

  if (!data || data.length === 0) return null;
  const ar = i18n.language?.startsWith('ar');
  return (
    <section aria-labelledby={`sources-${contentType}-${objectId}`} className="mt-4" data-testid="sources-panel">
      <h3 id={`sources-${contentType}-${objectId}`} className="text-sm font-semibold mb-2">{t('learn.sourcesTitle')}</h3>
      <ul className="space-y-2 text-sm">
        {data.map((c) => (
          <li key={c.id} className="rounded-lg bg-muted/50 p-2">
            <span className="font-medium">{(ar && c.source_title_ar) || c.source_title}</span>
            {c.page_or_section && <span className="text-muted-foreground"> · {c.page_or_section}</span>}
            {c.quote && <blockquote className="mt-1 text-muted-foreground">{c.quote}</blockquote>}
            {c.source_url && (
              <a className="block underline text-teal-700 min-h-6" href={c.source_url} target="_blank" rel="noopener noreferrer">
                {t('learn.sourcesOpen')}
              </a>
            )}
          </li>
        ))}
      </ul>
    </section>
  );
}
