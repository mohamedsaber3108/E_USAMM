import { useMemo, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Navigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { KeyRound } from 'lucide-react';
import SEO from '@/components/SEO';
import { adminApi, type AccessCompare, type AccessPermission, type AccessRole } from '@/api/admin';
import { Card, CardContent } from '@/components/ui/card';
import { useAdminGuard, AdminPageHeader, AdminLoadingSkeleton } from '@/components/admin/AdminShared';
import { useGuarded, inputClass, btnClass, primaryClass } from '@/components/admin/aiCost/useGuarded';

interface Form {
  id: number | null; // null = new role
  code: string;
  name: string;
  nameAr: string;
  perms: string[];
}
const EMPTY: Form = { id: null, code: '', name: '', nameAr: '', perms: [] };

export default function AdminRoles() {
  const { t } = useTranslation();
  const { isLoading: authLoading, isAdmin } = useAdminGuard();
  const qc = useQueryClient();
  const { ask, dialog } = useGuarded();
  const [selected, setSelected] = useState<number | null>(null);
  const [form, setForm] = useState<Form | null>(null);
  const [cloneCode, setCloneCode] = useState('');
  const [assignUser, setAssignUser] = useState('');
  const [assignUntil, setAssignUntil] = useState('');
  const [compareWith, setCompareWith] = useState('');
  const [compare, setCompare] = useState<AccessCompare | null>(null);
  const [note, setNote] = useState('');
  const [compareError, setCompareError] = useState(false);

  const roles = useQuery({
    queryKey: ['access-roles'],
    queryFn: async () => (await adminApi.access.roles()).data.results,
    enabled: !!isAdmin,
  });
  const perms = useQuery({
    queryKey: ['access-permissions'],
    queryFn: async () => (await adminApi.access.permissions()).data.results,
    enabled: !!isAdmin,
  });
  const detail = useQuery({
    queryKey: ['access-role', selected],
    queryFn: async () => (await adminApi.access.role(selected as number)).data,
    enabled: !!isAdmin && selected !== null,
  });

  const groups = useMemo(() => {
    const out: Record<string, NonNullable<typeof perms.data>> = {};
    for (const p of perms.data ?? []) (out[p.code.split('.')[0]] ??= []).push(p);
    return out;
  }, [perms.data]);

  if (authLoading) return <AdminLoadingSkeleton statCards={1} />;
  if (!isAdmin) return <Navigate to="/" replace />;

  // Plain words for a code: a written sentence where one exists, else "<action> <object>" from the code parts.
  // Static keys, so the keys can be searched and checked. A code the server adds later shows its raw word.
  const riskText: Record<string, string> = {
    export: t('adminRoles.risk.export'), pii: t('adminRoles.risk.pii'), access: t('adminRoles.risk.access'),
    money: t('adminRoles.risk.money'), ai: t('adminRoles.risk.ai'),
  };
  const riskTag: Record<string, string> = {
    export: t('adminRoles.riskTag.export'), pii: t('adminRoles.riskTag.pii'), access: t('adminRoles.riskTag.access'),
    money: t('adminRoles.riskTag.money'), ai: t('adminRoles.riskTag.ai'),
  };
  const sensitivityText: Record<string, string> = {
    low: t('adminRoles.sensitivity.low'), medium: t('adminRoles.sensitivity.medium'),
    high: t('adminRoles.sensitivity.high'), critical: t('adminRoles.sensitivity.critical'),
  };
  const areaText: Record<string, string> = {
    users: t('adminRoles.area.users'), audit: t('adminRoles.area.audit'), ops: t('adminRoles.area.ops'),
    analytics: t('adminRoles.area.analytics'), courses: t('adminRoles.area.courses'), careers: t('adminRoles.area.careers'),
    gamification: t('adminRoles.area.gamification'), notifications: t('adminRoles.area.notifications'),
    simulations: t('adminRoles.area.simulations'), programs: t('adminRoles.area.programs'), cards: t('adminRoles.area.cards'),
    finance: t('adminRoles.area.finance'), pricing: t('adminRoles.area.pricing'), legal: t('adminRoles.area.legal'),
    ai_agent: t('adminRoles.area.ai_agent'),
  };
  const actionText: Record<string, string> = {
    view: t('adminRoles.perm.action.view'), list: t('adminRoles.perm.action.list'), create: t('adminRoles.perm.action.create'),
    edit: t('adminRoles.perm.action.edit'), unpublish: t('adminRoles.perm.action.unpublish'), archive: t('adminRoles.perm.action.archive'),
    restore: t('adminRoles.perm.action.restore'), assign: t('adminRoles.perm.action.assign'), import: t('adminRoles.perm.action.import'),
    run: t('adminRoles.perm.action.run'), publish: t('adminRoles.perm.action.publish'), delete: t('adminRoles.perm.action.delete'),
    approve: t('adminRoles.perm.action.approve'), export: t('adminRoles.perm.action.export'), refund: t('adminRoles.perm.action.refund'),
    configure: t('adminRoles.perm.action.configure'),
  };
  const objectText: Record<string, string> = {
    user: t('adminRoles.perm.object.user'), grant: t('adminRoles.perm.object.grant'), session: t('adminRoles.perm.object.session'),
    log: t('adminRoles.perm.object.log'), flag: t('adminRoles.perm.object.flag'), backup: t('adminRoles.perm.object.backup'),
    report: t('adminRoles.perm.object.report'), course: t('adminRoles.perm.object.course'), bundle: t('adminRoles.perm.object.bundle'),
    certificate: t('adminRoles.perm.object.certificate'), roadmap: t('adminRoles.perm.object.roadmap'),
    challenge: t('adminRoles.perm.object.challenge'), message: t('adminRoles.perm.object.message'),
    simulation: t('adminRoles.perm.object.simulation'), program: t('adminRoles.perm.object.program'), card: t('adminRoles.perm.object.card'),
  };
  const explicitText: Record<string, string> = {
    finance_payment_view: t('adminRoles.perm.explicit.finance_payment_view'),
    finance_payment_refund: t('adminRoles.perm.explicit.finance_payment_refund'),
    finance_refund_approve: t('adminRoles.perm.explicit.finance_refund_approve'),
    pricing_price_edit: t('adminRoles.perm.explicit.pricing_price_edit'),
    finance_currency_configure: t('adminRoles.perm.explicit.finance_currency_configure'),
    finance_subscription_configure: t('adminRoles.perm.explicit.finance_subscription_configure'),
    finance_report_export: t('adminRoles.perm.explicit.finance_report_export'),
    finance_reconciliation_run: t('adminRoles.perm.explicit.finance_reconciliation_run'),
    legal_policy_publish: t('adminRoles.perm.explicit.legal_policy_publish'),
    legal_privacy_approve: t('adminRoles.perm.explicit.legal_privacy_approve'),
    ai_agent_use: t('adminRoles.perm.explicit.ai_agent_use'),
    ai_agent_plan: t('adminRoles.perm.explicit.ai_agent_plan'),
    ai_agent_approve: t('adminRoles.perm.explicit.ai_agent_approve'),
    pricing_view: t('adminRoles.perm.explicit.pricing_view'),
    pricing_package_edit: t('adminRoles.perm.explicit.pricing_package_edit'),
    pricing_package_publish: t('adminRoles.perm.explicit.pricing_package_publish'),
    pricing_override_grant: t('adminRoles.perm.explicit.pricing_override_grant'),
    users_pii_reveal: t('adminRoles.perm.explicit.users_pii_reveal'),
  };
  const meaning = (p: AccessPermission) => {
    const explicit = explicitText[p.code.replace(/\./g, '_')];
    if (explicit) return explicit;
    const [, obj, action] = p.code.split('.');
    return t('adminRoles.perm.compose', {
      action: actionText[action] ?? action,
      object: objectText[obj] ?? obj,
    });
  };
  const risky = (perms.data ?? []).filter((p) => p.risk && form?.perms.includes(p.code));

  const refresh = () => {
    qc.invalidateQueries({ queryKey: ['access-roles'] });
    qc.invalidateQueries({ queryKey: ['access-role'] });
  };
  const role: AccessRole | undefined = detail.data;
  const done = (msg: string) => () => {
    setNote(msg);
    setForm(null);
    refresh();
  };

  const save = () => {
    if (!form) return;
    const f = form;
    ask({
      title: f.id === null ? t('adminRoles.createTitle') : t('adminRoles.editTitle'),
      confirmLabel: t('adminRoles.save'),
      run: (reason) =>
        f.id === null
          ? adminApi.access.create({ code: f.code, name: f.name, name_ar: f.nameAr, permissions: f.perms, reason })
          : adminApi.access.update(f.id, { name: f.name, name_ar: f.nameAr, permissions: f.perms, reason }),
      after: done(t('adminRoles.saved')),
    });
  };

  const toggle = (code: string) =>
    setForm((f) => f && { ...f, perms: f.perms.includes(code) ? f.perms.filter((c) => c !== code) : [...f.perms, code].sort() });

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO title={t('adminRoles.title')} description={t('adminRoles.subtitle')} url="/admin/access/roles" />
      <AdminPageHeader icon={KeyRound} iconColor="text-teal-600" title={t('adminRoles.title')} subtitle={t('adminRoles.subtitle')}
        actions={<button type="button" className={primaryClass} onClick={() => setForm(EMPTY)}>{t('adminRoles.newRole')}</button>} />
      {note && <p role="status" className="mb-4 text-sm text-teal-700 text-start">{note}</p>}

      <div className="grid gap-6 md:grid-cols-3">
        <section aria-label={t('adminRoles.listLabel')} className="space-y-2">
          {roles.isError && <p role="alert" className="text-sm text-red-600 text-start">{t('adminRoles.loadFailed')}</p>}
          {(roles.data ?? []).map((r) => (
            <button key={r.id} type="button" aria-pressed={selected === r.id} data-testid={`role-${r.code}`}
              onClick={() => { setSelected(r.id); setForm(null); setCompare(null); }}
              className={`w-full text-start px-3 py-2 rounded-md border ${selected === r.id ? 'border-teal-700 bg-teal-50 dark:bg-teal-900/20' : 'border-gray-200 dark:border-gray-700'}`}>
              <span className="font-medium">{r.name}</span>{' '}
              <bdi dir="ltr" className="font-mono text-xs text-gray-500">{r.code}</bdi>
              <span className="block text-xs text-gray-500">
                {t('adminRoles.counts', { codes: r.permissions.length, members: r.members })}
                {r.is_system ? ` · ${t('adminRoles.system')}` : ''}
              </span>
            </button>
          ))}
        </section>

        <section className="md:col-span-2 space-y-4">
          {form ? (
            <Card><CardContent className="space-y-3 py-4 text-start" data-testid="role-form">
              <h2 className="font-semibold">{form.id === null ? t('adminRoles.createTitle') : t('adminRoles.editTitle')}</h2>
              {form.id === null && (
                <label className="block text-sm">{t('adminRoles.code')}
                  <input className={inputClass} dir="ltr" value={form.code} maxLength={63}
                    onChange={(e) => setForm({ ...form, code: e.target.value })} />
                </label>
              )}
              <label className="block text-sm">{t('adminRoles.name')}
                <input className={inputClass} value={form.name} maxLength={120} onChange={(e) => setForm({ ...form, name: e.target.value })} />
              </label>
              <label className="block text-sm">{t('adminRoles.nameAr')}
                <input className={inputClass} dir="rtl" value={form.nameAr} maxLength={120} onChange={(e) => setForm({ ...form, nameAr: e.target.value })} />
              </label>
              <p className="text-xs text-gray-500">{t('adminRoles.cannotGive')}</p>
              {risky.length > 0 && (
                <div role="alert" data-testid="risk-banner" className="rounded-md border border-amber-400 bg-amber-50 dark:bg-amber-900/20 p-2 text-xs">
                  <p className="font-medium">{t('adminRoles.riskBanner', { count: risky.length })}</p>
                  <ul className="list-disc ps-5">
                    {risky.map((p) => <li key={p.code}>{meaning(p)}: {riskText[p.risk as string] ?? p.risk}</li>)}
                  </ul>
                </div>
              )}
              {Object.entries(groups).map(([area, list]) => (
                <fieldset key={area} className="border border-gray-200 dark:border-gray-700 rounded-md p-2">
                  <legend className="px-1 text-sm font-medium">{areaText[area] ?? area}</legend>
                  <div className="grid gap-1">
                    {list.map((p) => (
                      <label key={p.code} className={`flex items-start gap-2 text-xs ${p.can_give ? '' : 'opacity-50'}`}>
                        <input type="checkbox" className="mt-0.5" checked={form.perms.includes(p.code)}
                          disabled={!p.can_give && !form.perms.includes(p.code)} onChange={() => toggle(p.code)} />
                        <span>
                          <span className="block">{meaning(p)}</span>
                          <bdi dir="ltr" className="font-mono text-gray-500">{p.code}</bdi>{' '}
                          <span className="text-gray-500">{sensitivityText[p.sensitivity] ?? p.sensitivity}</span>
                          {p.risk && (
                            <span className="ms-1 rounded bg-amber-100 dark:bg-amber-900/40 px-1 text-amber-900 dark:text-amber-200">
                              {riskTag[p.risk] ?? p.risk}
                            </span>
                          )}
                        </span>
                      </label>
                    ))}
                  </div>
                </fieldset>
              ))}
              <div className="flex gap-2">
                <button type="button" className={primaryClass} disabled={!form.name.trim() || (form.id === null && !form.code.trim())} onClick={save}>
                  {t('adminRoles.save')}
                </button>
                <button type="button" className={btnClass} onClick={() => setForm(null)}>{t('adminRoles.cancel')}</button>
              </div>
            </CardContent></Card>
          ) : role ? (
            <Card><CardContent className="space-y-4 py-4 text-start" data-testid="role-detail">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="font-semibold">{role.name} <bdi dir="ltr" className="font-mono text-xs text-gray-500">{role.code}</bdi></h2>
                {!role.is_system && (
                  <button type="button" className={btnClass}
                    onClick={() => setForm({ id: role.id, code: role.code, name: role.name, nameAr: role.name_ar, perms: role.permissions })}>
                    {t('adminRoles.edit')}
                  </button>
                )}
              </div>
              {role.is_system && <p className="text-xs text-gray-500">{t('adminRoles.systemNote')}</p>}
              <ul className="flex flex-wrap gap-1">
                {role.permissions.map((c) => {
                  const p = (perms.data ?? []).find((x) => x.code === c);
                  return (
                    <li key={c} className="text-xs px-1.5 py-0.5 rounded bg-gray-100 dark:bg-gray-800">
                      {p ? meaning(p) : ''} <bdi dir="ltr" className="font-mono text-gray-500">{c}</bdi>
                      {p?.risk && <span className="ms-1 text-amber-800 dark:text-amber-300">({riskTag[p.risk] ?? p.risk})</span>}
                    </li>
                  );
                })}
              </ul>

              <div className="space-y-2">
                <h3 className="text-sm font-medium">{t('adminRoles.cloneTitle')}</h3>
                <div className="flex gap-2">
                  <input aria-label={t('adminRoles.code')} className={inputClass} dir="ltr" value={cloneCode} maxLength={63} onChange={(e) => setCloneCode(e.target.value)} />
                  <button type="button" className={btnClass} disabled={!cloneCode.trim()}
                    onClick={() => ask({ title: t('adminRoles.cloneTitle'), confirmLabel: t('adminRoles.clone'),
                      run: (reason) => adminApi.access.clone(role.id, { code: cloneCode.trim(), reason }),
                      after: () => { setCloneCode(''); done(t('adminRoles.saved'))(); } })}>
                    {t('adminRoles.clone')}
                  </button>
                </div>
              </div>

              <div className="space-y-2">
                <h3 className="text-sm font-medium">{t('adminRoles.compareTitle')}</h3>
                <div className="flex gap-2">
                  <select aria-label={t('adminRoles.compareTitle')} className={inputClass} value={compareWith} onChange={(e) => setCompareWith(e.target.value)}>
                    <option value="">{t('adminRoles.pick')}</option>
                    {(roles.data ?? []).filter((r) => r.id !== role.id).map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
                  </select>
                  <button type="button" className={btnClass} disabled={!compareWith}
                    onClick={async () => {
                      setCompareError(false);
                      try {
                        setCompare((await adminApi.access.compare(role.id, Number(compareWith))).data);
                      } catch {
                        setCompare(null);
                        setCompareError(true);
                      }
                    }}>
                    {t('adminRoles.compare')}
                  </button>
                </div>
                {compareError && <p role="alert" className="text-xs text-red-600">{t('adminRoles.compareFailed')}</p>}
                {compare && (
                  <dl className="text-xs space-y-1" data-testid="role-compare">
                    <dt className="font-medium">{t('adminRoles.onlyIn', { role: compare.a })}</dt><dd dir="ltr">{compare.only_a.join(', ') || '-'}</dd>
                    <dt className="font-medium">{t('adminRoles.onlyIn', { role: compare.b })}</dt><dd dir="ltr">{compare.only_b.join(', ') || '-'}</dd>
                    <dt className="font-medium">{t('adminRoles.inBoth')}</dt><dd dir="ltr">{compare.both.join(', ') || '-'}</dd>
                  </dl>
                )}
              </div>

              <div className="space-y-2">
                <h3 className="text-sm font-medium">{t('adminRoles.assignTitle')}</h3>
                <div className="flex flex-wrap gap-2">
                  <input aria-label={t('adminRoles.userId')} className={`${inputClass} sm:w-32`} inputMode="numeric" value={assignUser}
                    onChange={(e) => setAssignUser(e.target.value.replace(/\D/g, ''))} />
                  <input aria-label={t('adminRoles.until')} type="datetime-local" className={`${inputClass} sm:w-56`} value={assignUntil}
                    onChange={(e) => setAssignUntil(e.target.value)} />
                  <button type="button" className={primaryClass} disabled={!assignUser}
                    onClick={() => ask({ title: t('adminRoles.assignTitle'), confirmLabel: t('adminRoles.assign'),
                      run: (reason) => adminApi.access.assign(role.id, { user_id: Number(assignUser), reason,
                        expires_at: assignUntil ? new Date(assignUntil).toISOString() : null }),
                      after: () => { setAssignUser(''); done(t('adminRoles.assigned'))(); } })}>
                    {t('adminRoles.assign')}
                  </button>
                  <button type="button" className={btnClass} disabled={!assignUser}
                    onClick={() => ask({ title: t('adminRoles.unassignTitle'), confirmLabel: t('adminRoles.unassign'), danger: true,
                      run: (reason) => adminApi.access.unassign(role.id, { user_id: Number(assignUser), reason }),
                      after: () => { setAssignUser(''); done(t('adminRoles.unassigned'))(); } })}>
                    {t('adminRoles.unassign')}
                  </button>
                </div>
                <p className="text-xs text-gray-500">{t('adminRoles.assignNote')}</p>
                <ul className="text-xs space-y-1">
                  {(role.member_list ?? []).map((m) => (
                    <li key={m.user_id}>#{m.user_id} <bdi dir="ltr">{m.email}</bdi>{m.expires_at ? ` · ${t('adminRoles.until')} ${new Date(m.expires_at).toLocaleDateString()}` : ''}</li>
                  ))}
                </ul>
              </div>
            </CardContent></Card>
          ) : (
            <p className="text-gray-500 text-start">{t('adminRoles.pickRole')}</p>
          )}
        </section>
      </div>
      {dialog}
    </div>
  );
}
