import { useState, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { Bdi } from '@/components/ui/Bdi';
import { fmtDate, fmtNumber } from '@/lib/formatAdmin';
import { AtRiskPanel, AttendancePanel, AutomationSwitch, VersionPanel } from './AdminCohortActions';
import { EmptyTab, TabState, useCohortData, useLocalized } from './AdminCohortShared';

// The nine tab panels of the cohort admin page (B3, P19 A1-T5). Each panel reads an endpoint that
// already exists. Communications and Certificates have no cohort endpoint yet: they show a plain
// empty state. WG-7 (AdminCohortActions.tsx) adds attendance marks, at-risk closing, automation
// switches and the version offer. B4 mounts the people import in Roster; B6 adds the owner overview.

type Props = { cohortId: number };

function Table({ heads, children }: { heads: string[]; children: ReactNode }) {
  return (
    <table className="w-full text-sm">
      <thead>
        <tr className="border-b">
          {heads.map((h) => (
            <th key={h} scope="col" className="text-start py-2 pe-3">{h}</th>
          ))}
        </tr>
      </thead>
      <tbody>{children}</tbody>
    </table>
  );
}

const Cell = ({ children }: { children: ReactNode }) => <td className="py-2 pe-3">{children}</td>;

interface Dash {
  funnel: { key: string; count: number; label_en: string; label_ar: string }[];
  states: { key: string; count: number; label_en: string; label_ar: string }[];
  progress: { from: number; to: number; count: number }[];
  attendance: {
    session: number; title_en: string; title_ar: string;
    present: number; absent: number; excused: number; unmarked: number; rate: number;
  }[];
  at_risk: { open: number; results: { task: number; user: number; reason_en: string; reason_ar: string }[] };
}

export function OverviewTab({ cohortId }: Props) {
  const { t } = useTranslation();
  const { lang, pick } = useLocalized();
  const q = useCohortData<Dash>(cohortId, 'dashboard');
  const d = q.data;
  return (
    <TabState query={q} empty={!d}>
      {d && (
        <div className="space-y-6">
          <section aria-label={t('b3.overview.funnel')}>
            <h2 className="font-semibold mb-2">{t('b3.overview.funnel')}</h2>
            <ul className="space-y-1">
              {d.funnel.map((f) => (
                <li key={f.key} className="flex gap-3">
                  <span className="w-48">{pick(f.label_en, f.label_ar)}</span>
                  <Bdi className="font-medium">{fmtNumber(f.count, lang)}</Bdi>
                </li>
              ))}
            </ul>
          </section>
          <section aria-label={t('b3.overview.progress')}>
            <h2 className="font-semibold mb-2">{t('b3.overview.progress')}</h2>
            <ul className="space-y-1">
              {d.progress.map((b) => (
                <li key={b.from} className="flex gap-3">
                  <Bdi className="w-48">{b.from === b.to ? `${b.from}%` : `${b.from}-${b.to}%`}</Bdi>
                  <Bdi className="font-medium">{fmtNumber(b.count, lang)}</Bdi>
                </li>
              ))}
            </ul>
          </section>
        </div>
      )}
    </TabState>
  );
}

interface Roster {
  count: number;
  capacity: number | null;
  seats_taken: number;
  results: { user_id: number; email: string; name: string; role: string; status: string; progress: number | null }[];
}

export function RosterTab({ cohortId }: Props) {
  const { t } = useTranslation();
  const { lang } = useLocalized();
  const q = useCohortData<Roster>(cohortId, 'roster');
  const r = q.data;
  const taken = fmtNumber(r?.seats_taken, lang);
  return (
    <TabState query={q} empty={!r || r.results.length === 0}>
      {r && (
        <div className="space-y-3">
          <p>
            {r.capacity
              ? t('b3.roster.seats', { taken, capacity: fmtNumber(r.capacity, lang) })
              : t('b3.roster.seatsOpen', { taken })}
          </p>
          <Table heads={[t('b3.roster.name'), t('b3.roster.email'), t('b3.roster.role'), t('b3.roster.status'), t('b3.roster.progress')]}>
            {r.results.map((m) => (
              <tr key={`${m.role}-${m.user_id}`} className="border-b">
                <Cell><Bdi>{m.name || '-'}</Bdi></Cell>
                <Cell><Bdi dir="ltr">{m.email}</Bdi></Cell>
                <Cell><Bdi>{m.role}</Bdi></Cell>
                <Cell><Bdi>{m.status}</Bdi></Cell>
                <Cell>{m.progress === null ? '-' : <Bdi>{`${fmtNumber(m.progress, lang)}%`}</Bdi>}</Cell>
              </tr>
            ))}
          </Table>
        </div>
      )}
    </TabState>
  );
}

interface Session {
  id: number; title_en: string; title_ar: string; starts_at: string | null; mode: string;
  is_published: boolean; is_cancelled: boolean;
}

export function SessionsTab({ cohortId }: Props) {
  const { t } = useTranslation();
  const { lang, pick } = useLocalized();
  const q = useCohortData<{ results: Session[] }>(cohortId, 'sessions');
  const [picked, setPicked] = useState<number | null>(null);
  const rows = q.data?.results ?? [];
  return (
    <TabState query={q} empty={rows.length === 0}>
      <Table heads={[t('b3.sessions.title'), t('b3.sessions.starts'), t('b3.sessions.mode'), t('b3.roster.status'), t('b3.attendance.title')]}>
        {rows.map((s) => (
          <tr key={s.id} className="border-b">
            <Cell>{pick(s.title_en, s.title_ar)}</Cell>
            <Cell><Bdi>{fmtDate(s.starts_at, lang, { withTime: true })}</Bdi></Cell>
            <Cell><Bdi>{s.mode}</Bdi></Cell>
            <Cell>{s.is_cancelled ? t('b3.sessions.cancelled') : s.is_published ? t('b3.sessions.published') : t('b3.sessions.draft')}</Cell>
            <Cell>
              <button
                type="button"
                className="px-2 py-1 border rounded text-xs"
                aria-expanded={picked === s.id}
                onClick={() => setPicked(picked === s.id ? null : s.id)}
              >
                {picked === s.id ? t('b3.attendance.hide') : t('b3.attendance.show')}
              </button>
            </Cell>
          </tr>
        ))}
      </Table>
      {picked !== null && <AttendancePanel cohortId={cohortId} sessionId={picked} />}
    </TabState>
  );
}

interface Material { id: number; kind: string; title_en: string; title_ar: string; visibility: string }

export function MaterialsTab({ cohortId }: Props) {
  const { t } = useTranslation();
  const { pick } = useLocalized();
  const q = useCohortData<{ results: Material[] }>(cohortId, 'materials');
  const rows = q.data?.results ?? [];
  return (
    <TabState query={q} empty={rows.length === 0}>
      <Table heads={[t('b3.materials.title'), t('b3.materials.kind'), t('b3.materials.visibility')]}>
        {rows.map((m) => (
          <tr key={m.id} className="border-b">
            <Cell>{pick(m.title_en, m.title_ar)}</Cell>
            <Cell><Bdi>{m.kind}</Bdi></Cell>
            <Cell><Bdi>{m.visibility}</Bdi></Cell>
          </tr>
        ))}
      </Table>
    </TabState>
  );
}

interface Assignment { id: number; title_en: string; title_ar: string; due_at: string | null; max_points: number | null; visibility: string }

export function AssignmentsTab({ cohortId }: Props) {
  const { t } = useTranslation();
  const { lang, pick } = useLocalized();
  const q = useCohortData<{ results: Assignment[] }>(cohortId, 'assignments');
  const rows = q.data?.results ?? [];
  return (
    <TabState query={q} empty={rows.length === 0}>
      <Table heads={[t('b3.assignments.title'), t('b3.assignments.due'), t('b3.assignments.points'), t('b3.assignments.visibility')]}>
        {rows.map((a) => (
          <tr key={a.id} className="border-b">
            <Cell>{pick(a.title_en, a.title_ar)}</Cell>
            <Cell><Bdi>{fmtDate(a.due_at, lang, { withTime: true })}</Bdi></Cell>
            <Cell><Bdi>{fmtNumber(a.max_points, lang)}</Bdi></Cell>
            <Cell><Bdi>{a.visibility}</Bdi></Cell>
          </tr>
        ))}
      </Table>
    </TabState>
  );
}

// No cohort-level messages endpoint yet. Filled by the campaign page (WG-5) and B4, not here.
export function CommunicationsTab() {
  const { t } = useTranslation();
  return <EmptyTab message={t('b3.empty.communications')} />;
}

export function TrackingTab({ cohortId }: Props) {
  const { t } = useTranslation();
  const { lang, pick } = useLocalized();
  const q = useCohortData<Dash>(cohortId, 'dashboard');
  const d = q.data;
  return (
    <TabState query={q} empty={!d}>
      {d && (
        <div className="space-y-6">
          <section aria-label={t('b3.tracking.states')}>
            <h2 className="font-semibold mb-2">{t('b3.tracking.states')}</h2>
            <ul className="flex flex-wrap gap-3">
              {d.states.map((s) => (
                <li key={s.key}>
                  {pick(s.label_en, s.label_ar)}: <Bdi>{fmtNumber(s.count, lang)}</Bdi>
                </li>
              ))}
            </ul>
          </section>
          <section aria-label={t('b3.tracking.attendance')}>
            <h2 className="font-semibold mb-2">{t('b3.tracking.attendance')}</h2>
            {d.attendance.length === 0 ? (
              <p>{t('b3.state.empty')}</p>
            ) : (
              <Table heads={[t('b3.tracking.session'), t('b3.tracking.present'), t('b3.tracking.absent'), t('b3.tracking.excused'), t('b3.tracking.unmarked'), t('b3.tracking.rate')]}>
                {d.attendance.map((a) => (
                  <tr key={a.session} className="border-b">
                    <Cell>{pick(a.title_en, a.title_ar)}</Cell>
                    <Cell><Bdi>{fmtNumber(a.present, lang)}</Bdi></Cell>
                    <Cell><Bdi>{fmtNumber(a.absent, lang)}</Bdi></Cell>
                    <Cell><Bdi>{fmtNumber(a.excused, lang)}</Bdi></Cell>
                    <Cell><Bdi>{fmtNumber(a.unmarked, lang)}</Bdi></Cell>
                    <Cell><Bdi>{`${fmtNumber(a.rate, lang)}%`}</Bdi></Cell>
                  </tr>
                ))}
              </Table>
            )}
          </section>
          <AtRiskPanel cohortId={cohortId} />
        </div>
      )}
    </TabState>
  );
}

// No cohort-level certificate endpoint yet (rules are per program, RQ-082). A later WG item wires it.
export function CertificatesTab() {
  const { t } = useTranslation();
  return <EmptyTab message={t('b3.empty.certificates')} />;
}

interface Automation { key: string; enabled: boolean; send_mode: string; effective_mode: string }

// Automations (switch on or off) and the program version view with the offer action (WG-7).
export function SettingsTab({ cohortId, programId }: Props & { programId: number }) {
  const { t } = useTranslation();
  const q = useCohortData<{ results: Automation[] }>(cohortId, 'automations');
  const rows = q.data?.results ?? [];
  return (
    <div className="space-y-8">
      <TabState query={q} empty={rows.length === 0}>
        <div className="space-y-3">
          <h2 className="font-semibold">{t('b3.settings.automations')}</h2>
          <p>{t('b3.settings.note')}</p>
          <Table heads={[t('b3.settings.key'), t('b3.settings.enabled'), t('b3.settings.mode'), t('b3.automations.action')]}>
            {rows.map((a) => (
              <tr key={a.key} className="border-b">
                <Cell><Bdi>{a.key}</Bdi></Cell>
                <Cell>{a.enabled ? t('b3.settings.yes') : t('b3.settings.no')}</Cell>
                <Cell><Bdi>{a.effective_mode}</Bdi></Cell>
                <Cell><AutomationSwitch cohortId={cohortId} row={a} /></Cell>
              </tr>
            ))}
          </Table>
        </div>
      </TabState>
      <VersionPanel cohortId={cohortId} programId={programId} />
    </div>
  );
}
