import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import client from '@/api/client';
import { fmtNumber } from '@/lib/formatAdmin';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

interface RightsRow {
  id: number;
  title: string;
  title_ar?: string;
  allowed_use: string;
  vendor?: string;
}
interface ChunkRow {
  id: number;
  order: number;
  heading_path: string;
  text: string;
}
interface Hit {
  chunk_id: number;
  score: number;
}
interface Paged<T> {
  results?: T[];
  page?: number;
  num_pages?: number;
}

const INPUT = 'px-3 py-2 border rounded-lg text-sm dark:bg-gray-800 dark:border-gray-700';
const BUTTON = 'px-3 py-2 bg-teal-600 text-white rounded-lg text-sm hover:bg-teal-700';

function RightsQueuePanel() {
  const { t, i18n } = useTranslation();
  const { data, isError } = useQuery({
    queryKey: ['kb-rights-queue'],
    queryFn: async () => (await client.get('/knowledge/kb-manager/rights-queue/')).data as Paged<RightsRow>,
  });
  const rows = data?.results ?? [];
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">{t('adminKnowledge.rightsTitle')}</CardTitle>
        <p className="text-xs text-gray-500">{t('adminKnowledge.rightsHelp')}</p>
      </CardHeader>
      <CardContent>
        {isError ? (
          <p role="alert" className="text-red-600 text-sm">{t('adminKnowledge.loadError')}</p>
        ) : rows.length === 0 ? (
          <p className="text-center py-6 text-gray-500">{t('adminKnowledge.rightsEmpty')}</p>
        ) : (
          <ul className="space-y-2">
            {rows.map((r) => (
              <li key={r.id} className="flex items-center justify-between p-2 bg-gray-50 dark:bg-gray-800 rounded">
                <span className="text-sm"><bdi>{i18n.language.startsWith('ar') && r.title_ar ? r.title_ar : r.title}</bdi></span>
                <span className="text-xs text-gray-500">
                  {t('adminKnowledge.allowedUse')}: <bdi>{r.allowed_use}</bdi>
                </span>
              </li>
            ))}
          </ul>
        )}
      </CardContent>
    </Card>
  );
}

function ChunkPreviewPanel() {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const [input, setInput] = useState('');
  const [doc, setDoc] = useState<number | null>(null);
  const [page, setPage] = useState(1);
  const { data, isError } = useQuery({
    queryKey: ['kb-chunks', doc, page],
    enabled: doc !== null,
    queryFn: async () =>
      (await client.get('/knowledge/kb-manager/chunks/', { params: { document: doc, page } }))
        .data as Paged<ChunkRow>,
  });
  const rows = data?.results ?? [];
  const pages = data?.num_pages ?? 1;
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">{t('adminKnowledge.chunksTitle')}</CardTitle>
        <p className="text-xs text-gray-500">{t('adminKnowledge.chunksHelp')}</p>
      </CardHeader>
      <CardContent>
        <form
          className="flex gap-2 mb-3"
          onSubmit={(e) => {
            e.preventDefault();
            const n = parseInt(input, 10);
            if (Number.isFinite(n) && n > 0) {
              setDoc(n);
              setPage(1);
            }
          }}
        >
          <input
            aria-label={t('adminKnowledge.documentId')}
            placeholder={t('adminKnowledge.documentId')}
            inputMode="numeric"
            dir="ltr"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            className={INPUT}
          />
          <button type="submit" className={BUTTON}>{t('adminKnowledge.load')}</button>
        </form>
        {doc === null ? null : isError ? (
          <p role="alert" className="text-red-600 text-sm">{t('adminKnowledge.loadError')}</p>
        ) : rows.length === 0 ? (
          <p className="text-center py-6 text-gray-500">{t('adminKnowledge.chunksEmpty')}</p>
        ) : (
          <>
            <ul className="space-y-2">
              {rows.map((c) => (
                <li key={c.id} className="p-2 bg-gray-50 dark:bg-gray-800 rounded text-sm">
                  <div className="text-xs text-gray-500">
                    <bdi>#{fmtNumber(c.order, lang)}</bdi> <bdi>{c.heading_path}</bdi>
                  </div>
                  <p dir="auto" className="break-words">{c.text}</p>
                </li>
              ))}
            </ul>
            <div className="flex items-center gap-3 mt-3">
              <button type="button" className={BUTTON} disabled={page <= 1} onClick={() => setPage(page - 1)}>
                {t('adminKnowledge.prev')}
              </button>
              <span className="text-xs">{t('adminKnowledge.pageOf', { page: fmtNumber(page, lang), pages: fmtNumber(pages, lang) })}</span>
              <button type="button" className={BUTTON} disabled={page >= pages} onClick={() => setPage(page + 1)}>
                {t('adminKnowledge.next')}
              </button>
            </div>
          </>
        )}
      </CardContent>
    </Card>
  );
}

function TestRetrievalPanel() {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const [input, setInput] = useState('');
  const [q, setQ] = useState('');
  const { data, isError } = useQuery({
    queryKey: ['kb-test-retrieval', q],
    enabled: q !== '',
    queryFn: async () =>
      (await client.get('/knowledge/kb-manager/test-retrieval/', { params: { q } })).data as Paged<Hit>,
  });
  const rows = data?.results ?? [];
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">{t('adminKnowledge.retrievalTitle')}</CardTitle>
        <p className="text-xs text-gray-500">{t('adminKnowledge.retrievalHelp')}</p>
      </CardHeader>
      <CardContent>
        <form
          className="flex gap-2 mb-3"
          onSubmit={(e) => {
            e.preventDefault();
            setQ(input.trim());
          }}
        >
          <input
            aria-label={t('adminKnowledge.query')}
            placeholder={t('adminKnowledge.query')}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            className={`${INPUT} flex-1`}
          />
          <button type="submit" className={BUTTON}>{t('adminKnowledge.run')}</button>
        </form>
        {q === '' ? null : isError ? (
          <p role="alert" className="text-red-600 text-sm">{t('adminKnowledge.loadError')}</p>
        ) : rows.length === 0 ? (
          <p className="text-center py-6 text-gray-500">{t('adminKnowledge.retrievalEmpty')}</p>
        ) : (
          <ol className="space-y-1 text-sm">
            {rows.map((h) => (
              <li key={h.chunk_id}>
                {t('adminKnowledge.chunkId')} <bdi>{fmtNumber(h.chunk_id, lang, { useGrouping: false })}</bdi> · {t('adminKnowledge.score')}{' '}
                <bdi>{fmtNumber(h.score, lang, { maximumFractionDigits: 4 })}</bdi>
              </li>
            ))}
          </ol>
        )}
      </CardContent>
    </Card>
  );
}

export default function KnowledgeManagerPanels() {
  return (
    <div className="space-y-4">
      <RightsQueuePanel />
      <ChunkPreviewPanel />
      <TestRetrievalPanel />
    </div>
  );
}
