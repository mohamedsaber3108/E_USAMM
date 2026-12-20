import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import client from '@/api/client';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';

import type { TFunction } from 'i18next';
import { fmtNumber } from '@/lib/formatAdmin';

// Static labels. Unknown check ids from the server show the raw id.
function checkLabel(id: string, t: TFunction): string {
  if (id === 'has_citable_sources') return t('adminKnowledge.activationCheck_has_citable_sources');
  if (id === 'internal_sources_would_list') return t('adminKnowledge.activationCheck_internal_sources_would_list');
  if (id === 'rights_unreviewed') return t('adminKnowledge.activationCheck_rights_unreviewed');
  if (id === 'revoked') return t('adminKnowledge.activationCheck_revoked');
  if (id === 'missing_license') return t('adminKnowledge.activationCheck_missing_license');
  return id;
}

interface Check {
  id: string;
  ok: boolean;
  count: number;
}
interface Report {
  flag_enabled: boolean;
  ready: boolean;
  checks: Check[];
}

/** Read-only P15-S2-T06 checklist. It shows the state and never changes the flag. */
export default function KnowledgeActivationPanel() {
  const { t, i18n } = useTranslation();
  const { data, isError } = useQuery({
    queryKey: ['kb-activation-check'],
    queryFn: async () => (await client.get('/knowledge/kb-manager/activation-check/')).data as Report,
  });
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">{t('adminKnowledge.activationTitle')}</CardTitle>
        <p className="text-xs text-gray-500">{t('adminKnowledge.activationHelp')}</p>
      </CardHeader>
      <CardContent>
        {isError && <p role="alert" className="text-red-600 text-sm">{t('adminKnowledge.loadError')}</p>}
        {data && (
          <>
            <p className="text-sm font-medium" data-testid="activation-flag">
              {data.flag_enabled ? t('adminKnowledge.activationFlagOn') : t('adminKnowledge.activationFlagOff')}{' '}
              {data.ready ? t('adminKnowledge.activationReady') : t('adminKnowledge.activationNotReady')}
            </p>
            <ul className="mt-2 space-y-1 text-sm">
              {data.checks.map((c) => (
                <li key={c.id} data-testid={`activation-${c.id}`}>
                  <strong>{c.ok ? t('adminKnowledge.activationPass') : t('adminKnowledge.activationFail')}</strong>
                  {' · '}
                  {checkLabel(c.id, t)} (<bdi>{fmtNumber(c.count, i18n.language)}</bdi>)
                </li>
              ))}
            </ul>
          </>
        )}
      </CardContent>
    </Card>
  );
}
