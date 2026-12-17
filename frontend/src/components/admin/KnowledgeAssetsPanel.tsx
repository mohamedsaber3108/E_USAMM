import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import client from '@/api/client';
import { fmtNumber } from '@/lib/formatAdmin';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

interface AssetRow {
  id: number;
  kind: string;
  concept_name: string;
  concept_name_ar?: string;
  text: string;
  text_ar?: string;
  status: 'draft' | 'approved' | 'retired';
  citation_count: number;
}
interface Shortfall {
  concept: number;
  name_en: string;
  name_ar?: string;
  have: number;
  need: number;
}
interface AssetsResponse {
  enabled?: boolean;
  results?: AssetRow[];
  quota?: { need: number; shortfalls: Shortfall[] };
}

const STATUS_KEY = {
  draft: 'adminKnowledge.assetStatusDraft',
  approved: 'adminKnowledge.assetStatusApproved',
  retired: 'adminKnowledge.assetStatusRetired',
} as const;
const URL_ = '/knowledge/kb-manager/assets/';
const BUTTON = 'px-2 py-1 bg-teal-600 text-white rounded text-xs hover:bg-teal-700 disabled:opacity-50';

export default function KnowledgeAssetsPanel() {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const lang = i18n.language;
  const ar = lang.startsWith('ar');
  const { data, isError } = useQuery({
    queryKey: ['kb-assets'],
    queryFn: async () => (await client.get(URL_)).data as AssetsResponse,
  });
  const change = useMutation({
    mutationFn: async (v: { id: number; status: string }) =>
      client.post(`${URL_}${v.id}/status/`, { status: v.status }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['kb-assets'] }),
  });
  const rows = data?.results ?? [];
  const short = data?.quota?.shortfalls ?? [];
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">{t('adminKnowledge.assetsTitle')}</CardTitle>
        <p className="text-xs text-gray-500">{t('adminKnowledge.assetsHelp')}</p>
      </CardHeader>
      <CardContent>
        {isError ? (
          <p role="alert" className="text-red-600 text-sm">{t('adminKnowledge.loadError')}</p>
        ) : data && data.enabled === false ? (
          <p className="text-center py-6 text-gray-500">{t('adminKnowledge.assetsOff')}</p>
        ) : (
          <>
            {data?.quota ? (
              <div className="mb-3 text-sm" data-testid="asset-quota">
                <p className="font-medium">{t('adminKnowledge.quotaTitle', { need: fmtNumber(data.quota.need, lang) })}</p>
                {short.length === 0 ? (
                  <p className="text-gray-500">{t('adminKnowledge.quotaOk')}</p>
                ) : (
                  <ul className="list-disc ps-5">
                    {short.map((s) => (
                      <li key={s.concept}>
                        <bdi>{ar && s.name_ar ? s.name_ar : s.name_en}</bdi>: <bdi>{fmtNumber(s.have, lang)}</bdi>/<bdi>{fmtNumber(s.need, lang)}</bdi>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
            ) : null}
            {change.isError ? (
              <p role="alert" className="text-red-600 text-sm mb-2">{t('adminKnowledge.assetChangeError')}</p>
            ) : null}
            {rows.length === 0 ? (
              <p className="text-center py-6 text-gray-500">{t('adminKnowledge.assetsEmpty')}</p>
            ) : (
              <ul className="space-y-2">
                {rows.map((a) => (
                  <li key={a.id} className="p-2 bg-gray-50 dark:bg-gray-800 rounded text-sm">
                    <div className="text-xs text-gray-500">
                      <bdi>{a.kind}</bdi> · <bdi>{ar && a.concept_name_ar ? a.concept_name_ar : a.concept_name}</bdi> ·{' '}
                      {t(STATUS_KEY[a.status])}
                    </div>
                    <p dir="auto" className="break-words">{ar && a.text_ar ? a.text_ar : a.text}</p>
                    <div className="flex gap-2 mt-1">
                      {a.status === 'draft' ? (
                        <button
                          type="button"
                          className={BUTTON}
                          disabled={change.isPending}
                          onClick={() => change.mutate({ id: a.id, status: 'approved' })}
                        >
                          {t('adminKnowledge.assetApprove')}
                        </button>
                      ) : null}
                      {a.status !== 'retired' ? (
                        <button
                          type="button"
                          className={BUTTON}
                          disabled={change.isPending}
                          onClick={() => change.mutate({ id: a.id, status: 'retired' })}
                        >
                          {t('adminKnowledge.assetRetire')}
                        </button>
                      ) : null}
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </>
        )}
      </CardContent>
    </Card>
  );
}
