import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import client from '@/api/client';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

import type { TFunction } from 'i18next';
import { fmtNumber } from '@/lib/formatAdmin';

// Static labels. Unknown run statuses from the server show the raw value.
function runStatusLabel(s: string, t: TFunction): string {
  if (s === 'queued') return t('adminKnowledge.runStatus_queued');
  if (s === 'running') return t('adminKnowledge.runStatus_running');
  if (s === 'done') return t('adminKnowledge.runStatus_done');
  if (s === 'failed') return t('adminKnowledge.runStatus_failed');
  return s;
}

interface Run {
  id: number;
  status: string;
}
interface IngestStatus {
  chunks_active?: number;
  documents_pending?: number;
  runs?: Run[];
}
interface DryReport {
  report?: { documents_chunked?: number; chunks_created?: number };
}

const BUTTON = 'px-3 py-2 bg-teal-600 text-white rounded-lg text-sm hover:bg-teal-700 disabled:opacity-50';
const INGEST_URL = '/knowledge/kb-manager/ingest/';

export default function KnowledgeIngestionPanel() {
  const { t, i18n } = useTranslation();
  const lang = i18n.language;
  const qc = useQueryClient();
  const [message, setMessage] = useState('');
  const [failed, setFailed] = useState(false);

  const { data, isError } = useQuery({
    queryKey: ['kb-ingest-status'],
    queryFn: async () => (await client.get(INGEST_URL)).data as IngestStatus,
  });

  const start = useMutation({
    mutationFn: async (dry: boolean) => (await client.post(INGEST_URL, dry ? { dry_run: true } : {})).data as DryReport,
    onSuccess: (res, dry) => {
      setFailed(false);
      setMessage(
        dry
          ? t('adminKnowledge.ingestDryResult', {
              docs: fmtNumber(res.report?.documents_chunked ?? 0, lang),
              chunks: fmtNumber(res.report?.chunks_created ?? 0, lang),
            })
          : t('adminKnowledge.ingestQueued'),
      );
      qc.invalidateQueries({ queryKey: ['kb-ingest-status'] });
    },
    onError: () => {
      setFailed(true);
      setMessage(t('adminKnowledge.ingestFailed'));
      qc.invalidateQueries({ queryKey: ['kb-ingest-status'] });
    },
  });

  const last = data?.runs?.[0];
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">{t('adminKnowledge.ingestTitle')}</CardTitle>
        <p className="text-xs text-gray-500">{t('adminKnowledge.ingestHelp')}</p>
      </CardHeader>
      <CardContent>
        {isError ? (
          <p role="alert" className="text-red-600 text-sm">{t('adminKnowledge.loadError')}</p>
        ) : (
          <p className="text-sm" data-testid="ingest-status">
            {t('adminKnowledge.ingestStatus', {
              chunks: fmtNumber(data?.chunks_active ?? 0, lang),
              pending: fmtNumber(data?.documents_pending ?? 0, lang),
            })}{' '}
            {last
              ? t('adminKnowledge.ingestLastRun', { status: runStatusLabel(last.status, t) })
              : t('adminKnowledge.ingestNoRun')}
          </p>
        )}
        <div className="flex gap-2 mt-3">
          <button type="button" className={BUTTON} disabled={start.isPending} onClick={() => start.mutate(false)}>
            {t('adminKnowledge.ingestRun')}
          </button>
          <button type="button" className={BUTTON} disabled={start.isPending} onClick={() => start.mutate(true)}>
            {t('adminKnowledge.ingestDry')}
          </button>
        </div>
        {message ? (
          <p role={failed ? 'alert' : 'status'} className={`text-sm mt-2 ${failed ? 'text-red-600' : ''}`}>
            {message}
          </p>
        ) : null}
      </CardContent>
    </Card>
  );
}
