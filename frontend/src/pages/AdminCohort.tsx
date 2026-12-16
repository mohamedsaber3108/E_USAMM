import { useState, type KeyboardEvent } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link, useParams } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { ChevronLeft } from 'lucide-react';
import SEO from '@/components/SEO';
import client from '@/api/client';
import { Bdi } from '@/components/ui/Bdi';
import { DirIcon } from '@/components/ui/DirIcon';
import { Badge } from '@/components/ui/badge';
import { fmtDate } from '@/lib/formatAdmin';
import { useLocalized } from './AdminCohortShared';
import {
  AssignmentsTab, CertificatesTab, CommunicationsTab, MaterialsTab,
  OverviewTab, RosterTab, SessionsTab, SettingsTab, TrackingTab,
} from './AdminCohortTabs';

// Cohort admin page (P19 A1-T5, item B3): /admin/programs/:id/cohorts/:cid with nine tabs.
// Route and guard: AdminRoute in App.tsx. Reads existing cohort endpoints only (see AdminCohortTabs).

const TABS = ['overview', 'roster', 'sessions', 'materials', 'assignments', 'communications', 'tracking', 'certificates', 'settings'] as const;
type Tab = (typeof TABS)[number];

interface CohortRow {
  id: number; name: string; status: string; program_title_en: string; program_title_ar: string;
  starts_on: string | null; ends_on: string | null;
}

export default function AdminCohort() {
  const { t, i18n } = useTranslation();
  const { lang, pick } = useLocalized();
  const { cid, id: pid } = useParams();
  const cohortId = Number(cid);
  const [tab, setTab] = useState<Tab>('overview');

  // The cohort header comes from the instructor cohorts list; the tabs work without it.
  const list = useQuery({
    queryKey: ['instructor-cohorts'],
    queryFn: async () => (await client.get<{ results: CohortRow[] }>('/programs/admin/instructor/cohorts/')).data,
    retry: false,
  });
  const cohort = list.data?.results.find((c) => c.id === cohortId);

  const labels: Record<Tab, string> = {
    overview: t('b3.tabs.overview'),
    roster: t('b3.tabs.roster'),
    sessions: t('b3.tabs.sessions'),
    materials: t('b3.tabs.materials'),
    assignments: t('b3.tabs.assignments'),
    communications: t('b3.tabs.communications'),
    tracking: t('b3.tabs.tracking'),
    certificates: t('b3.tabs.certificates'),
    settings: t('b3.tabs.settings'),
  };

  const onKey = (e: KeyboardEvent<HTMLButtonElement>) => {
    const rtl = i18n.dir(i18n.language) === 'rtl';
    const step = e.key === 'ArrowRight' ? (rtl ? -1 : 1) : e.key === 'ArrowLeft' ? (rtl ? 1 : -1) : 0;
    if (!step) return;
    e.preventDefault();
    const next = TABS[(TABS.indexOf(tab) + step + TABS.length) % TABS.length];
    setTab(next);
    document.getElementById(`cohort-tab-${next}`)?.focus();
  };

  if (!Number.isInteger(cohortId) || cohortId <= 0) {
    return <p className="container mx-auto px-4 py-8" role="alert">{t('b3.state.error')}</p>;
  }

  const title = cohort ? t('b3.titleNamed', { name: cohort.name }) : t('b3.title');
  const panel: Record<Tab, JSX.Element> = {
    overview: <OverviewTab cohortId={cohortId} />,
    roster: <RosterTab cohortId={cohortId} />,
    sessions: <SessionsTab cohortId={cohortId} />,
    materials: <MaterialsTab cohortId={cohortId} />,
    assignments: <AssignmentsTab cohortId={cohortId} />,
    communications: <CommunicationsTab />,
    tracking: <TrackingTab cohortId={cohortId} />,
    certificates: <CertificatesTab />,
    settings: <SettingsTab cohortId={cohortId} programId={Number(pid)} />,
  };

  return (
    <div className="container mx-auto px-4 py-8">
      <SEO title={title} description={title} url={`/admin/programs/cohorts/${cohortId}`} />
      <Link to="/admin/programs/cohorts" className="inline-flex items-center gap-1 text-teal-700 underline mb-3">
        <DirIcon><ChevronLeft className="h-4 w-4" /></DirIcon>
        {t('b3.back')}
      </Link>
      <h1 className="text-2xl font-bold">{title}</h1>
      {cohort && (
        <div className="mt-1 flex flex-wrap items-center gap-2 text-sm">
          <span>{pick(cohort.program_title_en, cohort.program_title_ar)}</span>
          <Badge variant="outline"><Bdi>{cohort.status}</Bdi></Badge>
          {cohort.starts_on && <Bdi>{fmtDate(cohort.starts_on, lang)}</Bdi>}
        </div>
      )}

      <div role="tablist" aria-label={t('b3.tabsLabel')} className="mt-6 flex flex-wrap gap-1 border-b">
        {TABS.map((id) => (
          <button
            key={id}
            id={`cohort-tab-${id}`}
            type="button"
            role="tab"
            aria-selected={tab === id}
            aria-controls={`cohort-panel-${id}`}
            tabIndex={tab === id ? 0 : -1}
            onClick={() => setTab(id)}
            onKeyDown={onKey}
            className={`px-3 py-2 text-sm border-b-2 ${tab === id ? 'border-teal-700 font-semibold' : 'border-transparent'}`}
          >
            {labels[id]}
          </button>
        ))}
      </div>
      <div role="tabpanel" id={`cohort-panel-${tab}`} aria-labelledby={`cohort-tab-${tab}`} className="mt-4">
        {panel[tab]}
      </div>
    </div>
  );
}
