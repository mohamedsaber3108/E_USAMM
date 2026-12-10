import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { Loader2 } from 'lucide-react';
import { aiCostApi, apiErrorText, LEVELS, type LimitInput, type LimitRow, type LimitsResponse } from '@/api/aiCost';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import LimitForm, { emptyForm, formFromRow } from './LimitForm';
import LiveSpend, { Bar } from './LiveSpend';
import { btnClass, dangerClass, primaryClass, useGuarded } from './useGuarded';

function FirstCapCard({ data, onDone }: { data: LimitsResponse; onDone: () => void }) {
  const { t } = useTranslation();
  const { ask, dialog } = useGuarded();
  return (
    <Card data-testid="aic-first-cap" role="region" aria-labelledby="aic-first-h" className="border-amber-400">
      <CardContent className="space-y-3 pt-4">
        <h2 id="aic-first-h" className="text-lg font-semibold text-start">{t('aiCost.firstCapTitle')}</h2>
        <p className="text-sm text-start">{t('aiCost.firstCapBody')}</p>
        <LimitForm
          idPrefix="aic-cap"
          initial={emptyForm}
          groups={data.groups}
          fixedGlobal
          submitLabel={t('aiCost.firstCapSave')}
          onSubmit={(body) =>
            ask({
              title: t('aiCost.firstCapTitle'),
              confirmLabel: t('aiCost.firstCapSave'),
              run: (reason) => aiCostApi.createLimit({ ...body, level: 'global', target: '', reason }),
              after: onDone,
            })
          }
        />
        {dialog}
      </CardContent>
    </Card>
  );
}

function FloorCard({ floor }: { floor: LimitsResponse['system_floor'] }) {
  const { t } = useTranslation();
  const today = floor.today;
  return (
    <Card data-testid="aic-floor">
      <CardContent className="space-y-3 pt-4 text-sm text-start">
        <h2 className="text-lg font-semibold">{t('aiCost.floorTitle')}</h2>
        <p>{t('aiCost.floorNote')}</p>
        <dl className="grid grid-cols-1 gap-3 md:grid-cols-2">
          <div>
            <dt className="font-medium">AI_DAILY_CALL_MAX</dt>
            <dd>
              <bdi dir="ltr">{today ? `${today.daily.used_today} / ${today.daily.cap}` : String(floor.AI_DAILY_CALL_MAX ?? '-')}</bdi>
              <Bar pct={today ? today.daily.pct : null} label="AI_DAILY_CALL_MAX" />
            </dd>
          </div>
          <div>
            <dt className="font-medium">AI_USER_DAILY_CALL_MAX</dt>
            <dd>
              <bdi dir="ltr">{today ? `${today.user.highest_used_today} / ${today.user.cap}` : String(floor.AI_USER_DAILY_CALL_MAX ?? '-')}</bdi>
              <Bar pct={today ? today.user.pct : null} label="AI_USER_DAILY_CALL_MAX" />
            </dd>
          </div>
        </dl>
        <p className="font-medium" data-testid="aic-floor-raise">{t('aiCost.floorRaise')}</p>
      </CardContent>
    </Card>
  );
}

export default function LimitsTab() {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const { ask, dialog } = useGuarded();
  const [editing, setEditing] = useState<LimitRow | 'new' | null>(null);

  const q = useQuery({ queryKey: ['aic-limits'], queryFn: async () => (await aiCostApi.limits()).data });
  const refresh = () => {
    qc.invalidateQueries({ queryKey: ['aic-limits'] });
    qc.invalidateQueries({ queryKey: ['aic-summary'] });
    qc.invalidateQueries({ queryKey: ['aic-projection'] });
  };

  if (q.isLoading) {
    return (
      <div className="flex justify-center py-10" role="status" aria-label={t('aiCost.loading')}>
        <Loader2 className="w-8 h-8 animate-spin text-gray-400" aria-hidden="true" />
      </div>
    );
  }
  if (q.isError || !q.data) {
    return <p role="alert" className="text-sm text-red-600 text-start">{apiErrorText(q.error, t('aiCost.loadFailed'))}</p>;
  }
  const data = q.data;

  // Nothing else can be edited until the owner has set the global safety cap.
  if (data.needs_global_cap) return <FirstCapCard data={data} onDone={refresh} />;

  const isAr = i18n.language?.startsWith('ar');
  const levelRows = (l: string) => data.results.filter((r) => r.level === l);

  const saveLimit = (body: Omit<LimitInput, 'reason'>) => {
    const edit = editing !== 'new' ? editing : null;
    ask({
      title: edit ? t('aiCost.editLimit') : t('aiCost.addLimit'),
      confirmLabel: t('aiCost.save'),
      run: (reason) => (edit ? aiCostApi.updateLimit(edit.id, { ...body, reason }) : aiCostApi.createLimit({ ...body, reason })),
      after: () => { setEditing(null); refresh(); },
    });
  };
  const toggleLimit = (r: LimitRow) =>
    ask({
      title: r.enabled ? t('aiCost.disableLimit') : t('aiCost.enableLimit'),
      confirmLabel: r.enabled ? t('aiCost.disable') : t('aiCost.enable'),
      run: (reason) => aiCostApi.updateLimit(r.id, { enabled: !r.enabled, reason }),
      after: refresh,
    });
  const removeLimit = (r: LimitRow) =>
    ask({
      title: t('aiCost.deleteLimit'),
      description: t('aiCost.deleteNote'),
      confirmLabel: t('aiCost.delete'),
      danger: true,
      run: (reason) => aiCostApi.deleteLimit(r.id, reason),
      after: refresh,
    });
  const toggleGroup = (id: number, enabled: boolean) =>
    ask({
      title: enabled ? t('aiCost.featureOn') : t('aiCost.featureOff'),
      confirmLabel: enabled ? t('aiCost.enable') : t('aiCost.disable'),
      danger: !enabled,
      run: (reason) => aiCostApi.setGroup(id, { enabled, reason }),
      after: refresh,
    });
  const togglePause = () =>
    ask({
      title: data.paused ? t('aiCost.resumeTitle') : t('aiCost.pauseTitle'),
      description: data.paused ? t('aiCost.resumeBody') : t('aiCost.pauseBody'),
      confirmLabel: data.paused ? t('aiCost.resume') : t('aiCost.pauseAll'),
      danger: !data.paused,
      run: (reason) => aiCostApi.setPause(!data.paused, reason),
      after: refresh,
    });

  return (
    <div className="space-y-8" data-testid="aic-limits-tab">
      <p role="note" className="text-sm text-gray-600 dark:text-gray-300 text-start">{t('aiCost.intro')}</p>

      {data.paused && (
        <div role="alert" data-testid="aic-paused-banner" className="rounded-md border border-red-500 bg-red-50 p-3 text-sm font-semibold text-red-800 dark:bg-red-950 dark:text-red-200 text-start">
          {t('aiCost.pausedBanner')}
        </div>
      )}

      <div className="flex flex-wrap items-center gap-3">
        <button type="button" className={data.paused ? primaryClass : dangerClass} onClick={togglePause} data-testid="aic-pause-btn">
          {data.paused ? t('aiCost.resume') : t('aiCost.pauseAll')}
        </button>
      </div>

      <section aria-labelledby="aic-feat-h" data-testid="aic-features">
        <h2 id="aic-feat-h" className="mb-2 text-lg font-semibold text-start">{t('aiCost.featuresTitle')}</h2>
        {data.groups.length === 0 ? (
          <p className="text-sm text-gray-500 dark:text-gray-400 text-start">{t('aiCost.featuresEmpty')}</p>
        ) : (
          <ul className="divide-y divide-gray-200 dark:divide-gray-700">
            {data.groups.map((g) => (
              <li key={g.id} className="flex items-center justify-between gap-2 py-2 text-sm" data-testid={`aic-group-${g.key}`}>
                <span className="text-start">{isAr && g.name_ar ? g.name_ar : g.name_en} <bdi dir="ltr" className="text-gray-500">({g.key})</bdi></span>
                <span className="flex items-center gap-2">
                  <Badge>{g.enabled ? t('aiCost.on') : t('aiCost.off')}</Badge>
                  <button type="button" className={btnClass} onClick={() => toggleGroup(g.id, !g.enabled)}>
                    {g.enabled ? t('aiCost.turnOff') : t('aiCost.turnOn')}
                  </button>
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <FloorCard floor={data.system_floor} />

      <section aria-labelledby="aic-lim-h" data-testid="aic-limits">
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
          <h2 id="aic-lim-h" className="text-lg font-semibold text-start">{t('aiCost.limitsTitle')}</h2>
          {editing === null && <button type="button" className={primaryClass} onClick={() => setEditing('new')}>{t('aiCost.addLimit')}</button>}
        </div>
        {editing !== null && (
          <Card className="mb-4"><CardContent className="pt-4">
            <LimitForm
              key={editing === 'new' ? 'new' : editing.id}
              idPrefix="aic-lim"
              initial={editing === 'new' ? emptyForm : formFromRow(editing)}
              groups={data.groups}
              submitLabel={t('aiCost.save')}
              onSubmit={saveLimit}
              onCancel={() => setEditing(null)}
            />
          </CardContent></Card>
        )}
        <div className="space-y-4">
          {LEVELS.map((l) => {
            const rows = levelRows(l);
            return (
              <div key={l} data-testid={`aic-level-${l}`}>
                <h3 className="text-sm font-semibold text-start">{t(`aiCost.levels.${l}`)}</h3>
                {rows.length === 0 ? (
                  <p className="text-sm text-gray-500 dark:text-gray-400 text-start">{t('aiCost.noLimitsAtLevel')}</p>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm text-start">
                      <thead>
                        <tr>
                          <th className="px-2 py-1 text-start">{t('aiCost.target')}</th>
                          <th className="px-2 py-1 text-start">{t('aiCost.amount')}</th>
                          <th className="px-2 py-1 text-start">{t('aiCost.period')}</th>
                          <th className="px-2 py-1 text-start">{t('aiCost.thresholds')}</th>
                          <th className="px-2 py-1 text-start">{t('aiCost.actionAt100')}</th>
                          <th className="px-2 py-1 text-start">{t('aiCost.status')}</th>
                          <th className="px-2 py-1" />
                        </tr>
                      </thead>
                      <tbody>
                        {rows.map((r) => (
                          <tr key={r.id} id={`aic-limit-${r.id}`} data-testid={`aic-limit-${r.id}`} className="border-t border-gray-200 dark:border-gray-700">
                            <td className="px-2 py-1">
                              <bdi dir="ltr">{r.target || '-'}{r.feature_group ? ` [${r.feature_group}]` : ''}</bdi>
                              {r.override_type && <Badge>{t(`aiCost.overrides.${r.override_type}`)}</Badge>}
                            </td>
                            <td className="px-2 py-1"><bdi dir="ltr">{r.amount} {t(`aiCost.metrics.${r.metric}`)}</bdi></td>
                            <td className="px-2 py-1">{t(`aiCost.periods.${r.period}`)}</td>
                            <td className="px-2 py-1"><bdi dir="ltr">{r.thresholds.length ? r.thresholds.join(', ') + '%' : '-'}</bdi></td>
                            <td className="px-2 py-1">{t(`aiCost.actions.${r.action_at_100}`)}</td>
                            <td className="px-2 py-1"><Badge>{r.enabled ? t('aiCost.on') : t('aiCost.off')}</Badge></td>
                            <td className="px-2 py-1">
                              <span className="flex flex-wrap gap-1">
                                <button type="button" className={btnClass} onClick={() => setEditing(r)}>{t('aiCost.edit')}</button>
                                <button type="button" className={btnClass} onClick={() => toggleLimit(r)}>{r.enabled ? t('aiCost.disable') : t('aiCost.enable')}</button>
                                <button type="button" className={btnClass} onClick={() => removeLimit(r)}>{t('aiCost.delete')}</button>
                              </span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            );
          })}
          <div data-testid="aic-level-org">
            <h3 className="text-sm font-semibold text-start">{t('aiCost.levels.org')}</h3>
            <p className="text-sm text-gray-500 dark:text-gray-400 text-start">{t('aiCost.comingLater')}</p>
          </div>
        </div>
      </section>

      <LiveSpend />
      {dialog}
    </div>
  );
}
