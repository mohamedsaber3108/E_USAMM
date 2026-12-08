import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from 'react';
import { useTranslation } from 'react-i18next';
import AdvisorsPanel from './AdvisorsPanel';
import CommandDashboard from './CommandDashboard';
import ReportCharts from './ReportCharts';
import { newlyUnlocked } from './v3';
import EventInbox from './EventInbox';
import KpiChart from './KpiChart';
import LeverPanel from './LeverPanel';
import RewindPanel from './RewindPanel';
import WhatIfPanel from './WhatIfPanel';
import {
  advance, createActionSender, finish, getSeries,
  type SeriesPage, type SessionView,
} from './operateApi';

const TABS = ['charts', 'levers', 'inbox'] as const;
type Tab = (typeof TABS)[number];

interface Props {
  initial: SessionView;
  onFinished: (sessionId?: number) => void;
}

// shortcut: only the first page of the series (100 ticks) is charted; follow next_start for longer scenarios.
export default function OperateStage({ initial, onFinished }: Props) {
  const { t, i18n } = useTranslation();
  const lang = (i18n.language || 'en').startsWith('ar') ? 'ar' : 'en';
  const [view, setView] = useState<SessionView>(initial);
  const [tab, setTab] = useState<Tab>('charts');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const names = useMemo(() => Object.keys(view.state).sort(), [view.state]);
  const [name, setName] = useState(names.includes('customers') ? 'customers' : names[0] ?? '');
  const [page, setPage] = useState<SeriesPage | null>(null);
  // A rewind switches to a new session, so the sender (and its retry id) is per session.
  const sender = useMemo(() => ({ current: createActionSender(view.session_id) }), [view.session_id]);
  const tabRefs = useRef<Record<string, HTMLButtonElement | null>>({});

  useEffect(() => {
    let live = true;
    if (!name) return;
    getSeries(view.session_id, name)
      .then((p) => live && setPage(p))
      .catch(() => live && setPage(null));
    return () => {
      live = false;
    };
  }, [view.session_id, view.tick, name]);

  // P25-A2: sparklines for the dashboard. Only while the server sends v3 data.
  const v3 = view.v3;
  const [spark, setSpark] = useState<Record<string, (number | null)[]>>({});
  useEffect(() => {
    if (!v3) return;
    let live = true;
    Promise.all(names.slice(0, 8).map((n) => getSeries(view.session_id, n).then((p) => [n, p.series[n] ?? []] as const)))
      .then((rows) => live && setSpark(Object.fromEntries(rows)))
      .catch(() => live && setSpark({}));
    return () => {
      live = false;
    };
  }, [!!v3, view.session_id, view.tick, names.join(',')]); // eslint-disable-line react-hooks/exhaustive-deps
  const opened = newlyUnlocked(v3?.unlock, view.tick)
    .map((id) => view.levers[id]?.var).filter(Boolean).join(', ');

  const remaining = view.ticks_total - view.tick;
  const over = remaining <= 0;

  async function run(job: () => Promise<SessionView | void>) {
    setBusy(true);
    setError(false);
    try {
      const next = await job();
      if (next) setView((v) => ({ ...v, ...next }));
    } catch {
      setError(true);
    } finally {
      setBusy(false);
    }
  }

  const onTabKey = (e: KeyboardEvent, i: number) => {
    const dir = (document.dir || 'ltr') === 'rtl' ? -1 : 1;
    let j = i;
    if (e.key === 'ArrowRight') j = (i + dir + TABS.length) % TABS.length;
    else if (e.key === 'ArrowLeft') j = (i - dir + TABS.length) % TABS.length;
    else if (e.key === 'Home') j = 0;
    else if (e.key === 'End') j = TABS.length - 1;
    else return;
    e.preventDefault();
    setTab(TABS[j]);
    tabRefs.current[TABS[j]]?.focus();
  };

  const show = (id: Tab) => (tab === id ? 'block' : 'hidden') + ' md:block';
  return (
    <div>
      <h1 className="text-2xl font-bold">{t('simPlayV2.operate.title')}</h1>
      <p className="mt-1" aria-live="polite">
        {t('simPlayV2.operate.tickOf')} <bdi dir="ltr">{view.tick} / {view.ticks_total}</bdi>
      </p>
      {error && (
        <p role="alert" className="mt-2">{t('simPlayV2.operate.error')}</p>
      )}

      {opened && <p role="status" className="mt-2">{t('simPlayV2.operate.dash.unlocked', { name: opened })}</p>}
      {v3 && (
        <div className="mt-4">
          <CommandDashboard state={view.state} series={spark} targets={v3.targets} alerts={v3.alerts} lang={lang} />
          {v3.reports && <ReportCharts reports={v3.reports} />}
        </div>
      )}

      <div role="tablist" aria-label={t('simPlayV2.operate.title')} className="mt-3 flex gap-2 md:hidden">
        {TABS.map((id, i) => (
          <button key={id} id={`sim-tab-${id}`} type="button" role="tab" aria-selected={tab === id}
            aria-controls={`sim-panel-${id}`} tabIndex={tab === id ? 0 : -1}
            ref={(el) => { tabRefs.current[id] = el; }}
            className={`rounded border px-3 py-1 ${tab === id ? 'font-bold' : ''}`}
            onClick={() => setTab(id)} onKeyDown={(e) => onTabKey(e, i)}>
            {t(`simPlayV2.operate.tab.${id}`)}
          </button>
        ))}
      </div>

      <div className="mt-4 grid gap-6 md:grid-cols-2">
        <div id="sim-panel-charts" role="tabpanel" aria-labelledby="sim-tab-charts" className={show('charts')}>
          <label htmlFor="sim-kpi-select" className="block text-sm">{t('simPlayV2.operate.chooseKpi')}</label>
          <select id="sim-kpi-select" className="rounded border p-1" value={name}
            onChange={(e) => setName(e.target.value)}>
            {names.map((n) => <option key={n} value={n}>{n}</option>)}
          </select>
          <KpiChart name={name} ticks={page?.ticks ?? []} values={page?.series[name] ?? []} lang={lang}
            label={t('simPlayV2.operate.chartLabel')} emptyText={t('simPlayV2.operate.chartEmpty')} />
        </div>
        <div id="sim-panel-levers" role="tabpanel" aria-labelledby="sim-tab-levers" className={show('levers')}>
          <LeverPanel levers={view.levers} state={view.state} pending={view.pending} lang={lang}
            unlock={v3?.unlock} tick={view.tick} disabled={busy || over}
            onApply={(lever, value) => run(() => sender.current(lever, value))} />
          <div className="mt-4 flex flex-wrap gap-2">
            <button type="button" className="rounded bg-primary px-4 py-2 text-primary-foreground"
              disabled={busy || remaining < 1} onClick={() => run(() => advance(view.session_id, 1))}>
              {t('simPlayV2.operate.advance1')}
            </button>
            <button type="button" className="rounded border px-4 py-2"
              disabled={busy || remaining < 7} onClick={() => run(() => advance(view.session_id, 7))}>
              {t('simPlayV2.operate.advance7')}
            </button>
          </div>
          {!over && (
            <WhatIfPanel sessionId={view.session_id} levers={view.levers} state={view.state} disabled={busy} />
          )}
          {over && (
            <div className="mt-4">
              <p role="status">{t('simPlayV2.operate.over')}</p>
              <button type="button" className="mt-2 rounded bg-primary px-4 py-2 text-primary-foreground"
                disabled={busy}
                onClick={() => run(async () => { await finish(view.session_id); onFinished(view.session_id); })}>
                {t('simPlayV2.operate.finish')}
              </button>
            </div>
          )}
        </div>
        <div id="sim-panel-inbox" role="tabpanel" aria-labelledby="sim-tab-inbox"
          className={`${show('inbox')} md:col-span-2`}>
          <EventInbox events={view.events} />
        </div>
        <div className="md:col-span-2">
          <RewindPanel sessionId={view.session_id} tick={view.tick} disabled={busy}
            onView={(next) => { setError(false); setView(next); }} />
          <AdvisorsPanel sessionId={view.session_id} lang={lang} ticksLeft={remaining} disabled={busy || over}
            onView={(next) => setView((v) => ({ ...v, ...next }))} />
        </div>
      </div>
    </div>
  );
}
