import { useState, type FormEvent } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Link, Navigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import SEO from '@/components/SEO';
import StaffStepUp from '@/components/admin/StaffStepUp';
import { aiControlApi, type AIBudgetInput, type AIBudgetRow, type AICredential, type AIRouteSaved } from '@/api';
import { Card, CardContent } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Loader2, KeyRound } from 'lucide-react';
import LimitsTab from '@/components/admin/aiCost/LimitsTab';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton } from '@/components/admin/AdminShared';
import { fmtNumber } from '@/lib/formatAdmin';

const TABS = ['credentials', 'routes', 'switches', 'budgets', 'limits', 'status'] as const;
type Tab = (typeof TABS)[number];
const PROVIDERS = ['bedrock', 'openai', 'anthropic', 'google_gemini', 'azure_openai', 'openai_compatible'];
// Same values as services.ai_service.TaskType.
const TASKS = [
  'course_generation', 'sandbox_search', 'template_generation', 'card_formatting', 'diagnostic_questions',
  'bundle_recommendation', 'answer_correction', 'learning_coach', 'assessment_analysis', 'path_recommendation',
  'tutor_response', 'evaluation', 'quiz_variants', 'reengagement', 'course_request_detection',
  'simulation_narrative', 'simulation_evaluation', 'simulation_hint', 'simulation_debrief',
  'simulation_world_gen', 'simulation_template', 'course_enhancement', 'assessment_generation',
];

// The API error text is shown as the server sent it.
function errorText(err: unknown, fallback: string): string {
  const d = (err as { response?: { data?: { detail?: unknown; secret?: unknown } } })?.response?.data;
  if (typeof d?.detail === 'string') return d.detail;
  if (Array.isArray(d?.secret)) return d.secret.join(' ');
  return fallback;
}

const inputClass =
  'w-full rounded-md border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 px-3 py-2 text-sm text-start';
const btnClass =
  'px-3 py-1.5 text-sm rounded-md bg-gray-100 dark:bg-gray-800 hover:bg-gray-200 dark:hover:bg-gray-700 disabled:opacity-50';
const primaryClass = 'px-3 py-1.5 text-sm rounded-md bg-teal-700 text-white hover:bg-teal-800 disabled:opacity-50';

function CredentialsTab() {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const [reason, setReason] = useState('');
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');
  const [rotateId, setRotateId] = useState<number | null>(null);
  const [secret, setSecret] = useState('');
  const [adding, setAdding] = useState(false);
  const [form, setForm] = useState({ provider: 'bedrock', label: '', region: '' });

  const { data, isLoading, isError } = useQuery({
    queryKey: ['ai-control-credentials'],
    queryFn: async () => (await aiControlApi.credentials()).data.results,
  });

  const done = (text: string) => {
    setMsg(text);
    setErr('');
    setSecret('');
    setRotateId(null);
    setAdding(false);
    qc.invalidateQueries({ queryKey: ['ai-control-credentials'] });
  };
  const fail = (e: unknown) => {
    setMsg('');
    setErr(errorText(e, t('adminAIControl.saveError')));
  };
  const needReason = () => {
    if (reason.trim()) return false;
    setMsg('');
    setErr(t('adminAIControl.reasonRequired'));
    return true;
  };

  const test = useMutation({
    mutationFn: (id: number) => aiControlApi.testCredential(id, reason.trim()),
    onSuccess: (r) => done(r.data.validated ? t('adminAIControl.testOk') : t('adminAIControl.testBad')),
    onError: fail,
  });
  const rotate = useMutation({
    mutationFn: (id: number) => aiControlApi.rotateCredential(id, { secret, reason: reason.trim() }),
    onSuccess: () => done(t('adminAIControl.rotated')),
    onError: fail,
  });
  const create = useMutation({
    mutationFn: () =>
      aiControlApi.createCredential({ ...form, label: form.label.trim(), secret, reason: reason.trim() }),
    onSuccess: () => done(t('adminAIControl.added')),
    onError: fail,
  });

  const fmt = (iso: string) => new Date(iso).toLocaleString(i18n.language?.startsWith('ar') ? 'ar-EG' : 'en-US');
  const rows: AICredential[] = data ?? [];
  const busy = test.isPending || rotate.isPending || create.isPending;

  return (
    <div className="space-y-4">
      <p className="text-sm text-gray-600 dark:text-gray-300 text-start">{t('adminAIControl.neverShown')}</p>
      <div>
        <label htmlFor="aic-reason" className="block text-sm font-medium text-start">
          {t('adminAIControl.reasonLabel')}
        </label>
        <input
          id="aic-reason"
          type="text"
          maxLength={500}
          autoComplete="off"
          className={inputClass}
          value={reason}
          onChange={(e) => setReason(e.target.value)}
        />
      </div>
      {msg && <p role="status" className="text-sm text-green-700 dark:text-green-300 text-start">{msg}</p>}
      {err && <p role="alert" className="text-sm text-red-600 text-start">{err}</p>}

      {isLoading ? (
        <div className="flex justify-center py-10" role="status" aria-label={t('adminAIControl.loading')}>
          <Loader2 className="w-8 h-8 animate-spin text-gray-400" aria-hidden="true" />
        </div>
      ) : isError ? (
        <p role="alert" className="text-sm text-red-600 text-start">{t('adminAIControl.loadFailed')}</p>
      ) : rows.length === 0 ? (
        <p className="text-sm text-gray-500 dark:text-gray-400 text-start" data-testid="aic-empty">
          {t('adminAIControl.credentialsEmpty')}
        </p>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {rows.map((c) => (
            <Card key={c.id} data-testid={`cred-${c.id}`}>
              <CardContent className="space-y-2 pt-4 text-sm text-start">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold">
                    <bdi dir="ltr">{c.provider}</bdi> / <bdi dir="ltr">{c.label}</bdi>
                  </span>
                  <Badge>{c.is_active ? t('adminAIControl.active') : t('adminAIControl.inactive')}</Badge>
                </div>
                <p className="text-gray-500 dark:text-gray-400">
                  {t('adminAIControl.hint')}: <bdi dir="ltr" className="font-mono">{c.fingerprint}</bdi>
                </p>
                <p className="text-gray-500 dark:text-gray-400">
                  {t('adminAIControl.lastTest')}:{' '}
                  {c.last_tested_at ? (
                    <>
                      <bdi>{fmt(c.last_tested_at)}</bdi>{' '}
                      {c.last_test_ok ? t('adminAIControl.testOkShort') : t('adminAIControl.testBadShort')}
                    </>
                  ) : (
                    t('adminAIControl.never')
                  )}
                </p>
                <div className="flex gap-2">
                  <button
                    type="button"
                    className={btnClass}
                    disabled={busy}
                    onClick={() => !needReason() && test.mutate(c.id)}
                  >
                    {t('adminAIControl.test')}
                  </button>
                  <button
                    type="button"
                    className={btnClass}
                    disabled={busy}
                    onClick={() => {
                      setRotateId(rotateId === c.id ? null : c.id);
                      setSecret('');
                    }}
                  >
                    {t('adminAIControl.rotate')}
                  </button>
                </div>
                {rotateId === c.id && (
                  <form
                    className="space-y-2"
                    onSubmit={(e) => {
                      e.preventDefault();
                      if (!needReason()) rotate.mutate(c.id);
                    }}
                  >
                    <label htmlFor={`aic-new-secret-${c.id}`} className="block font-medium">
                      {t('adminAIControl.newSecret')}
                    </label>
                    <input
                      id={`aic-new-secret-${c.id}`}
                      type="password"
                      autoComplete="off"
                      className={inputClass}
                      value={secret}
                      onChange={(e) => setSecret(e.target.value)}
                    />
                    <button type="submit" className={primaryClass} disabled={busy || !secret}>
                      {t('adminAIControl.rotateConfirm')}
                    </button>
                  </form>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {!adding ? (
        <button type="button" className={btnClass} onClick={() => { setAdding(true); setSecret(''); }}>
          {t('adminAIControl.add')}
        </button>
      ) : (
        <form
          className="space-y-2 max-w-md"
          onSubmit={(e) => {
            e.preventDefault();
            if (!needReason()) create.mutate();
          }}
        >
          <label htmlFor="aic-provider" className="block text-sm font-medium">{t('adminAIControl.provider')}</label>
          <select
            id="aic-provider"
            className={inputClass}
            value={form.provider}
            onChange={(e) => setForm({ ...form, provider: e.target.value })}
          >
            {PROVIDERS.map((p) => <option key={p} value={p}>{p}</option>)}
          </select>
          <label htmlFor="aic-label" className="block text-sm font-medium">{t('adminAIControl.label')}</label>
          <input id="aic-label" type="text" maxLength={80} className={inputClass} value={form.label}
            onChange={(e) => setForm({ ...form, label: e.target.value })} />
          <label htmlFor="aic-region" className="block text-sm font-medium">{t('adminAIControl.region')}</label>
          <input id="aic-region" type="text" maxLength={40} className={inputClass} value={form.region}
            onChange={(e) => setForm({ ...form, region: e.target.value })} />
          <label htmlFor="aic-secret" className="block text-sm font-medium">{t('adminAIControl.secretJson')}</label>
          <input id="aic-secret" type="password" autoComplete="off" className={inputClass} value={secret}
            onChange={(e) => setSecret(e.target.value)} />
          <div className="flex gap-2">
            <button type="submit" className={primaryClass} disabled={busy || !secret || !form.label.trim()}>
              {t('adminAIControl.addConfirm')}
            </button>
            <button type="button" className={btnClass} onClick={() => { setAdding(false); setSecret(''); }}>
              {t('adminAIControl.cancel')}
            </button>
          </div>
        </form>
      )}
    </div>
  );
}

function RoutesTab() {
  const { t } = useTranslation();
  const [form, setForm] = useState({
    task: TASKS[0], provider: 'bedrock', model_id: '', fallback: '', enabled: true, reason: '',
  });
  const [saved, setSaved] = useState<AIRouteSaved | null>(null);
  const [err, setErr] = useState('');
  const [resetMsg, setResetMsg] = useState('');
  const qc = useQueryClient();

  const routes = useQuery({
    queryKey: ['ai-control-routes'],
    queryFn: async () => (await aiControlApi.routes()).data.results,
  });
  const refresh = () => qc.invalidateQueries({ queryKey: ['ai-control-routes'] });

  const save = useMutation({
    mutationFn: () =>
      aiControlApi.saveRoute({
        task: form.task,
        provider: form.provider,
        model_id: form.model_id.trim(),
        fallback: form.fallback.split(',').map((m) => m.trim()).filter(Boolean),
        enabled: form.enabled,
        reason: form.reason.trim(),
      }),
    onSuccess: (r) => { setSaved(r.data); setErr(''); setResetMsg(''); refresh(); },
    onError: (e) => { setSaved(null); setErr(errorText(e, t('adminAIControl.saveError'))); },
  });
  const reset = useMutation({
    mutationFn: (task: string) => aiControlApi.resetRoute(task, form.reason.trim()),
    onSuccess: (_r, task) => { setResetMsg(t('adminAIControl.routeResetDone', { task })); setErr(''); setSaved(null); refresh(); },
    onError: (e) => { setResetMsg(''); setErr(errorText(e, t('adminAIControl.saveError'))); },
  });
  const askReset = (task: string) => {
    if (!form.reason.trim()) {
      setResetMsg('');
      setErr(t('adminAIControl.routeResetNeedsReason'));
      return;
    }
    reset.mutate(task);
  };

  return (
    <div className="space-y-4">
      <p role="note" className="text-sm text-gray-600 dark:text-gray-300 text-start">{t('adminAIControl.routesNoList')}</p>
      {routes.isLoading ? (
        <div className="flex justify-center py-6" role="status" aria-label={t('adminAIControl.loading')}>
          <Loader2 className="w-6 h-6 animate-spin text-gray-400" aria-hidden="true" />
        </div>
      ) : routes.isError ? (
        <p role="alert" className="text-sm text-red-600 text-start">{t('adminAIControl.routesLoadFailed')}</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-start" data-testid="aic-routes">
            <thead>
              <tr className="text-start">
                <th className="px-2 py-1 text-start">{t('adminAIControl.task')}</th>
                <th className="px-2 py-1 text-start">{t('adminAIControl.modelId')}</th>
                <th className="px-2 py-1 text-start">{t('adminAIControl.fallback')}</th>
                <th className="px-2 py-1" />
              </tr>
            </thead>
            <tbody>
              {(routes.data ?? []).map((r) => (
                <tr key={r.task} data-testid={`route-${r.task}`} className="border-t border-gray-200 dark:border-gray-700">
                  <td className="px-2 py-1"><bdi dir="ltr">{r.task}</bdi></td>
                  <td className="px-2 py-1">
                    <bdi dir="ltr" className="font-mono">{r.model_id}</bdi>{' '}
                    <Badge>
                      {r.source === 'override' ? t('adminAIControl.routeSourceOverride') : t('adminAIControl.routeSourceDefault')}
                    </Badge>
                    {r.source === 'override' && !r.enabled && (
                      <span className="text-amber-700 dark:text-amber-300"> {t('adminAIControl.routeOff')}</span>
                    )}
                  </td>
                  <td className="px-2 py-1"><bdi dir="ltr" className="font-mono">{r.fallback.join(', ')}</bdi></td>
                  <td className="px-2 py-1">
                    {r.source === 'override' && (
                      <button type="button" className={btnClass} disabled={reset.isPending} onClick={() => askReset(r.task)}>
                        {t('adminAIControl.routeReset')}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {resetMsg && <p role="status" className="text-sm text-green-700 dark:text-green-300 text-start">{resetMsg}</p>}
      {saved && (
        <div role="status" className="text-sm text-green-700 dark:text-green-300 text-start">
          <p>{t('adminAIControl.routeSaved', { task: saved.task })}</p>
          {saved.warning && <p className="text-amber-700 dark:text-amber-300">{saved.warning}</p>}
        </div>
      )}
      {err && <p role="alert" className="text-sm text-red-600 text-start">{err}</p>}
      <form
        className="space-y-2 max-w-md"
        onSubmit={(e) => {
          e.preventDefault();
          if (!form.reason.trim() || !form.model_id.trim()) {
            setSaved(null);
            setErr(t('adminAIControl.routeRequired'));
            return;
          }
          save.mutate();
        }}
      >
        <label htmlFor="aic-task" className="block text-sm font-medium">{t('adminAIControl.task')}</label>
        <select id="aic-task" className={inputClass} value={form.task}
          onChange={(e) => setForm({ ...form, task: e.target.value })}>
          {TASKS.map((x) => <option key={x} value={x}>{x}</option>)}
        </select>
        <label htmlFor="aic-rprovider" className="block text-sm font-medium">{t('adminAIControl.provider')}</label>
        <select id="aic-rprovider" className={inputClass} value={form.provider}
          onChange={(e) => setForm({ ...form, provider: e.target.value })}>
          {PROVIDERS.map((p) => <option key={p} value={p}>{p}</option>)}
        </select>
        <label htmlFor="aic-model" className="block text-sm font-medium">{t('adminAIControl.modelId')}</label>
        <input id="aic-model" type="text" maxLength={200} dir="ltr" className={inputClass} value={form.model_id}
          onChange={(e) => setForm({ ...form, model_id: e.target.value })} />
        <label htmlFor="aic-fallback" className="block text-sm font-medium">{t('adminAIControl.fallback')}</label>
        <input id="aic-fallback" type="text" dir="ltr" className={inputClass} value={form.fallback}
          onChange={(e) => setForm({ ...form, fallback: e.target.value })} />
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={form.enabled}
            onChange={(e) => setForm({ ...form, enabled: e.target.checked })} />
          {t('adminAIControl.enabled')}
        </label>
        <label htmlFor="aic-rreason" className="block text-sm font-medium">{t('adminAIControl.reasonLabel')}</label>
        <input id="aic-rreason" type="text" maxLength={500} autoComplete="off" className={inputClass} value={form.reason}
          onChange={(e) => setForm({ ...form, reason: e.target.value })} />
        <button type="submit" className={primaryClass} disabled={save.isPending}>
          {t('adminAIControl.routeSave')}
        </button>
      </form>
    </div>
  );
}

function SwitchesTab() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const [reason, setReason] = useState('');
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  const { data, isLoading, isError } = useQuery({
    queryKey: ['ai-control-switches'],
    queryFn: async () => (await aiControlApi.switches()).data,
  });
  const toggle = useMutation({
    mutationFn: (d: { scope: string; enabled: boolean }) => aiControlApi.setSwitch({ ...d, reason: reason.trim() }),
    onSuccess: (r) => {
      setMsg(t('adminAIControl.switchSaved'));
      setErr('');
      qc.setQueryData(['ai-control-switches'], r.data);
    },
    onError: (e) => { setMsg(''); setErr(errorText(e, t('adminAIControl.saveError'))); },
  });
  const flip = (scope: string, enabled: boolean) => {
    if (!reason.trim()) {
      setMsg('');
      setErr(t('adminAIControl.reasonRequired'));
      return;
    }
    toggle.mutate({ scope, enabled });
  };

  if (isLoading) {
    return (
      <div className="flex justify-center py-10" role="status" aria-label={t('adminAIControl.loading')}>
        <Loader2 className="w-8 h-8 animate-spin text-gray-400" aria-hidden="true" />
      </div>
    );
  }
  if (isError || !data) {
    return <p role="alert" className="text-sm text-red-600 text-start">{t('adminAIControl.switchesLoadFailed')}</p>;
  }

  const rows = [
    { scope: 'global', label: t('adminAIControl.switchGlobal'), on: data.enabled },
    ...data.tasks.map((x) => ({ scope: x, label: x, on: !data.disabled_tasks.includes(x) })),
  ];

  return (
    <div className="space-y-4">
      <p role="note" className="text-sm text-gray-600 dark:text-gray-300 text-start">{t('adminAIControl.switchesNote')}</p>
      <div>
        <label htmlFor="aic-sreason" className="block text-sm font-medium text-start">
          {t('adminAIControl.switchReasonLabel')}
        </label>
        <input id="aic-sreason" type="text" maxLength={500} autoComplete="off" className={inputClass} value={reason}
          onChange={(e) => setReason(e.target.value)} />
      </div>
      {msg && <p role="status" className="text-sm text-green-700 dark:text-green-300 text-start">{msg}</p>}
      {err && <p role="alert" className="text-sm text-red-600 text-start">{err}</p>}
      <ul className="divide-y divide-gray-200 dark:divide-gray-700">
        {rows.map((r) => (
          <li key={r.scope} data-testid={`switch-${r.scope}`} className="flex items-center justify-between gap-2 py-2 text-sm">
            <span className={r.scope === 'global' ? 'font-semibold' : ''}><bdi dir="ltr">{r.label}</bdi></span>
            <span className="flex items-center gap-2">
              <Badge>{r.on ? t('adminAIControl.switchOn') : t('adminAIControl.switchOff')}</Badge>
              <button type="button" className={btnClass} disabled={toggle.isPending} onClick={() => flip(r.scope, !r.on)}>
                {r.on ? t('adminAIControl.switchTurnOff') : t('adminAIControl.switchTurnOn')}
              </button>
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

const emptyBudget = {
  scope: 'global', period: 'daily' as 'daily' | 'monthly', max_calls: '', max_tokens: '', max_usd: '',
  alert_pct: '80', enabled: true, reason: '',
};

// '' means no limit. Anything else must be a whole number of 0 or more.
function wholeOrNull(v: string): number | null | undefined {
  if (v.trim() === '') return null;
  return /^\d+$/.test(v.trim()) ? Number(v.trim()) : undefined;
}

function BudgetsTab() {
  const { t, i18n } = useTranslation();
  const qc = useQueryClient();
  const [form, setForm] = useState(emptyBudget);
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');

  const { data, isLoading, isError } = useQuery({
    queryKey: ['ai-control-budgets'],
    queryFn: async () => (await aiControlApi.budgets()).data,
  });
  const save = useMutation({
    mutationFn: (d: AIBudgetInput) => aiControlApi.saveBudget(d),
    onSuccess: () => {
      setMsg(t('adminAIControl.budgetSaved'));
      setErr('');
      qc.invalidateQueries({ queryKey: ['ai-control-budgets'] });
    },
    onError: (e) => { setMsg(''); setErr(errorText(e, t('adminAIControl.saveError'))); },
  });

  const submit = (e: FormEvent) => {
    e.preventDefault();
    const max_calls = wholeOrNull(form.max_calls);
    const max_tokens = wholeOrNull(form.max_tokens);
    const usd = form.max_usd.trim();
    const alert_pct = /^\d+$/.test(form.alert_pct.trim()) ? Number(form.alert_pct.trim()) : -1;
    if (
      max_calls === undefined || max_tokens === undefined || alert_pct < 0 || alert_pct > 100 ||
      (usd !== '' && !/^\d+(\.\d{1,2})?$/.test(usd))
    ) {
      setMsg('');
      setErr(t('adminAIControl.budgetInvalid'));
      return;
    }
    if (!form.reason.trim()) {
      setMsg('');
      setErr(t('adminAIControl.reasonRequired'));
      return;
    }
    save.mutate({
      scope: form.scope, period: form.period, max_calls, max_tokens, max_usd: usd === '' ? null : usd,
      alert_pct, enabled: form.enabled, reason: form.reason.trim(),
    });
  };

  const edit = (b: AIBudgetRow) => {
    setMsg('');
    setErr('');
    setForm({
      scope: b.scope, period: b.period, max_calls: b.max_calls == null ? '' : String(b.max_calls),
      max_tokens: b.max_tokens == null ? '' : String(b.max_tokens), max_usd: b.max_usd ?? '',
      alert_pct: String(b.alert_pct), enabled: b.enabled, reason: '',
    });
  };

  const scopeLabel = (s: string) => (s === 'global' ? t('adminAIControl.budgetScopeGlobal') : s);
  const periodLabel = (p: string) => (p === 'daily' ? t('adminAIControl.budgetDaily') : t('adminAIControl.budgetMonthly'));
  const stateLabel = (s: AIBudgetRow['state']) =>
    ({ ok: t('adminAIControl.budgetStateOk'), alert: t('adminAIControl.budgetStateAlert'),
       breached: t('adminAIControl.budgetStateBreached'), off: t('adminAIControl.budgetStateOff') })[s];
  const line = (label: string, used: number, limit: number | string | null) =>
    `${label}: ${fmtNumber(used, i18n.language, { useGrouping: false, maximumFractionDigits: 6 })} / ${
      limit == null
        ? t('adminAIControl.budgetNoLimit')
        : typeof limit === 'number'
          ? fmtNumber(limit, i18n.language, { useGrouping: false, maximumFractionDigits: 6 })
          : limit
    }`;

  if (isLoading) {
    return (
      <div className="flex justify-center py-10" role="status" aria-label={t('adminAIControl.loading')}>
        <Loader2 className="w-8 h-8 animate-spin text-gray-400" aria-hidden="true" />
      </div>
    );
  }
  if (isError || !data) {
    return <p role="alert" className="text-sm text-red-600 text-start">{t('adminAIControl.budgetsLoadFailed')}</p>;
  }

  return (
    <div className="space-y-4">
      <p role="note" className="text-sm text-gray-600 dark:text-gray-300 text-start">{t('adminAIControl.budgetsNote')}</p>
      {data.alerts.length > 0 && (
        <div role="alert" data-testid="budget-alerts" className="rounded-md border border-amber-400 bg-amber-50 dark:bg-amber-950 p-3 text-sm text-start">
          <p className="font-semibold">{t('adminAIControl.budgetsAlerts')}</p>
          <ul className="list-disc ps-5">
            {data.alerts.map((a) => (
              <li key={`${a.scope}-${a.period}`}>
                {t(a.state === 'breached' ? 'adminAIControl.budgetBreachedText' : 'adminAIControl.budgetAlertText', {
                  scope: scopeLabel(a.scope), period: periodLabel(a.period),
                })}
              </li>
            ))}
          </ul>
        </div>
      )}
      {data.results.length === 0 ? (
        <p className="text-sm text-gray-500 dark:text-gray-400 text-start" data-testid="budgets-empty">
          {t('adminAIControl.budgetsEmpty')}
        </p>
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {data.results.map((b) => (
            <Card key={b.id} data-testid={`budget-${b.scope}-${b.period}`}>
              <CardContent className="space-y-1 pt-4 text-sm text-start">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-semibold"><bdi dir="ltr">{scopeLabel(b.scope)}</bdi> / {periodLabel(b.period)}</span>
                  <Badge>{stateLabel(b.state)}</Badge>
                </div>
                <p>{line(t('adminAIControl.budgetCalls'), b.used.calls, b.max_calls)}</p>
                <p>{line(t('adminAIControl.budgetTokens'), b.used.tokens, b.max_tokens)}</p>
                <p>{line(t('adminAIControl.budgetUsd'), b.used.usd, b.max_usd)}</p>
                <button type="button" className={btnClass} onClick={() => edit(b)}>{t('adminAIControl.budgetEdit')}</button>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
      {msg && <p role="status" className="text-sm text-green-700 dark:text-green-300 text-start">{msg}</p>}
      {err && <p role="alert" className="text-sm text-red-600 text-start">{err}</p>}
      <form className="space-y-2 max-w-md" onSubmit={submit}>
        <label htmlFor="aic-bscope" className="block text-sm font-medium">{t('adminAIControl.budgetScope')}</label>
        <select id="aic-bscope" className={inputClass} value={form.scope} onChange={(e) => setForm({ ...form, scope: e.target.value })}>
          {data.scopes.map((s) => <option key={s} value={s}>{scopeLabel(s)}</option>)}
        </select>
        <label htmlFor="aic-bperiod" className="block text-sm font-medium">{t('adminAIControl.budgetPeriod')}</label>
        <select id="aic-bperiod" className={inputClass} value={form.period}
          onChange={(e) => setForm({ ...form, period: e.target.value as 'daily' | 'monthly' })}>
          <option value="daily">{t('adminAIControl.budgetDaily')}</option>
          <option value="monthly">{t('adminAIControl.budgetMonthly')}</option>
        </select>
        <label htmlFor="aic-bcalls" className="block text-sm font-medium">{t('adminAIControl.budgetMaxCalls')}</label>
        <input id="aic-bcalls" type="text" inputMode="numeric" dir="ltr" className={inputClass} value={form.max_calls}
          onChange={(e) => setForm({ ...form, max_calls: e.target.value })} />
        <label htmlFor="aic-btokens" className="block text-sm font-medium">{t('adminAIControl.budgetMaxTokens')}</label>
        <input id="aic-btokens" type="text" inputMode="numeric" dir="ltr" className={inputClass} value={form.max_tokens}
          onChange={(e) => setForm({ ...form, max_tokens: e.target.value })} />
        <label htmlFor="aic-busd" className="block text-sm font-medium">{t('adminAIControl.budgetMaxUsd')}</label>
        <input id="aic-busd" type="text" inputMode="decimal" dir="ltr" className={inputClass} value={form.max_usd}
          onChange={(e) => setForm({ ...form, max_usd: e.target.value })} />
        <label htmlFor="aic-balert" className="block text-sm font-medium">{t('adminAIControl.budgetAlertPct')}</label>
        <input id="aic-balert" type="text" inputMode="numeric" dir="ltr" className={inputClass} value={form.alert_pct}
          onChange={(e) => setForm({ ...form, alert_pct: e.target.value })} />
        <label className="flex items-center gap-2 text-sm">
          <input type="checkbox" checked={form.enabled} onChange={(e) => setForm({ ...form, enabled: e.target.checked })} />
          {t('adminAIControl.budgetEnabled')}
        </label>
        <label htmlFor="aic-breason" className="block text-sm font-medium">{t('adminAIControl.budgetReason')}</label>
        <input id="aic-breason" type="text" maxLength={500} autoComplete="off" className={inputClass} value={form.reason}
          onChange={(e) => setForm({ ...form, reason: e.target.value })} />
        <button type="submit" className={primaryClass} disabled={save.isPending}>{t('adminAIControl.budgetSave')}</button>
      </form>
    </div>
  );
}

export default function AdminAIControl() {
  const { t, i18n } = useTranslation();
  const { user, isLoading: authLoading, isAdmin } = useAdminGuard();
  const [tab, setTab] = useState<Tab>('credentials');
  // The "Budgets & Limits" tab is for Super Admin only (the API enforces it too).
  const visibleTabs = TABS.filter((id) => id !== 'limits' || !!user?.is_superuser);

  if (authLoading) return <AdminLoadingSkeleton statCards={3} />;
  if (!isAdmin) return <Navigate to="/" replace />;

  const dir = i18n.language?.startsWith('ar') ? 'rtl' : 'ltr';
  const tabLabels: Record<Tab, string> = {
    credentials: t('adminAIControl.tabs.credentials'),
    routes: t('adminAIControl.tabs.routes'),
    switches: t('adminAIControl.tabs.switches'),
    budgets: t('adminAIControl.tabs.budgets'),
    limits: t('adminAIControl.tabs.limits'),
    status: t('adminAIControl.tabs.status'),
  };

  return (
    <div className="container mx-auto px-4 py-8" dir={dir} data-testid="aic-root">
      <SEO title={t('adminAIControl.title')} description={t('adminAIControl.subtitle')} url="/admin/ai-control" />
      <AdminPageHeader
        icon={KeyRound}
        iconColor="text-indigo-600"
        title={t('adminAIControl.title')}
        subtitle={t('adminAIControl.subtitle')}
      />
      <p className="mb-4 text-sm text-start">
        <Link to="/admin/feature-flags" data-testid="aic-launch-link" className="text-teal-700 underline dark:text-teal-300">
          {t('adminAIControl.launchStateLink')}
        </Link>
      </p>
      <StaffStepUp />
      <div role="tablist" aria-label={t('adminAIControl.title')} className="mb-6 flex gap-2">
        {visibleTabs.map((id) => (
          <button
            key={id}
            type="button"
            role="tab"
            id={`aic-tab-${id}`}
            aria-selected={tab === id}
            aria-controls={`aic-panel-${id}`}
            onClick={() => setTab(id)}
            className={`px-4 py-2 text-sm rounded-md ${tab === id ? 'bg-teal-700 text-white' : btnClass}`}
          >
            {tabLabels[id]}
          </button>
        ))}
      </div>
      <div role="tabpanel" id={`aic-panel-${tab}`} aria-labelledby={`aic-tab-${tab}`}>
        {tab === 'credentials' && <CredentialsTab />}
        {tab === 'routes' && <RoutesTab />}
        {tab === 'switches' && <SwitchesTab />}
        {tab === 'budgets' && <BudgetsTab />}
        {tab === 'limits' && user?.is_superuser && <LimitsTab />}
        {tab === 'status' && (
          <p role="note" className="text-sm text-gray-600 dark:text-gray-300 text-start">
            {t('adminAIControl.statusNote')}
          </p>
        )}
      </div>
    </div>
  );
}
