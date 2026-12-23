/** Admin sidebar config (P06 A2): groups, routes, label keys and icon names. */

export type AdminIconName =
  | 'dashboard' | 'courses' | 'bundles' | 'learningPaths' | 'roadmaps' | 'knowledge'
  | 'challenges' | 'certificates' | 'standards' | 'users' | 'notifications' | 'finance'
  | 'pricing' | 'generator' | 'analytics' | 'health' | 'audit' | 'integrations'
  | 'flags' | 'backup' | 'approvals' | 'xp';

export interface AdminNavItem {
  labelKey: string; // adminNav.items.<labelKey>
  path: string; // must match a route in App.tsx
  icon: AdminIconName;
  superuserOnly?: boolean; // menu hint only; the server still decides access
  flag?: string; // server flag key; the item stays hidden until this flag is on
  routeReady?: boolean; // flagged items only: set true by the PR that adds the route; otherwise never rendered
}

/** A flagged item shows only when its route exists and its flag is on. */
export function isNavItemVisible(item: AdminNavItem, isOn: (flag: string) => boolean): boolean {
  return !item.flag || (item.routeReady === true && isOn(item.flag));
}

export interface AdminNavGroup {
  key: string; // adminNav.groups.<key>
  items: AdminNavItem[];
}

// ONE list drives the sidebar and the command palette. Add a new /admin route here and in App.tsx.
export const ADMIN_NAV_GROUPS: AdminNavGroup[] = [
  { key: 'overview', items: [{ labelKey: 'dashboard', path: '/admin', icon: 'dashboard' }] },
  {
    key: 'learningContent',
    items: [
      { labelKey: 'courses', path: '/admin/courses', icon: 'courses' },
      { labelKey: 'learningPaths', path: '/admin/learning-paths', icon: 'learningPaths' },
      { labelKey: 'roadmaps', path: '/admin/roadmaps', icon: 'roadmaps' },
      { labelKey: 'knowledge', path: '/admin/knowledge', icon: 'knowledge' },
      { labelKey: 'challenges', path: '/admin/challenges', icon: 'challenges' },
      { labelKey: 'xpRules', path: '/admin/xp-rules', icon: 'xp' },
      { labelKey: 'certificates', path: '/admin/certificates', icon: 'certificates' },
      { labelKey: 'contentStandards', path: '/admin/content-standards', icon: 'standards' },
      { labelKey: 'practiceTemplates', path: '/admin/practice-templates', icon: 'standards' },
      { labelKey: 'programs', path: '/admin/programs', icon: 'learningPaths' },
      { labelKey: 'masarPrograms', path: '/admin/programs/masar', icon: 'learningPaths' },
      { labelKey: 'cohortDashboard', path: '/admin/programs/cohorts', icon: 'learningPaths' },
      { labelKey: 'gradingQueue', path: '/admin/programs/grading', icon: 'approvals', flag: 'PROGRAMS_ASSIGNMENTS_ENABLED', routeReady: true },
      // B2: hidden until PROGRAM_BUILDER_ENABLED is on (probed from the builder API, which answers 404 while off).
      { labelKey: 'programBuilder', path: '/admin/programs/builder', icon: 'generator', flag: 'PROGRAM_BUILDER_ENABLED', routeReady: true },
      { labelKey: 'certApproval', path: '/admin/programs/certificates', icon: 'certificates', flag: 'PROGRAMS_CERT_RULES_ENABLED', routeReady: true },
      { labelKey: 'certOverview', path: '/admin/programs/certificates/overview', icon: 'certificates', flag: 'PROGRAMS_CERT_RULES_ENABLED', routeReady: true },
      { labelKey: 'decks', path: '/admin/decks', icon: 'learningPaths', flag: 'DECKS_ENABLED', routeReady: true },
    ],
  },
  {
    key: 'usersAccess',
    items: [
      { labelKey: 'users', path: '/admin/users', icon: 'users' },
      { labelKey: 'notifications', path: '/admin/notifications', icon: 'notifications' },
      { labelKey: 'approvals', path: '/admin/approvals', icon: 'approvals' },
      { labelKey: 'inbox', path: '/admin/inbox', icon: 'notifications' },
      { labelKey: 'discussionsModeration', path: '/admin/discussions', icon: 'notifications' },
      // P06-S2-T02, T06: hidden until the server flag admin_access_enabled is on.
      { labelKey: 'accessRoles', path: '/admin/access/roles', icon: 'users', flag: 'ADMIN_ACCESS_ENABLED', routeReady: true },
      { labelKey: 'accessDirectory', path: '/admin/access/directory', icon: 'users', flag: 'ADMIN_ACCESS_ENABLED', routeReady: true },
      { labelKey: 'accessExport', path: '/admin/access/export', icon: 'users', flag: 'USERS_BULK_ENABLED', routeReady: true },
    ],
  },
  {
    // P20-A7: entries without routeReady are not rendered. A later wave adds the Route in App.tsx and sets routeReady: true.
    key: 'learnerOps',
    items: [
      { labelKey: 'opsLive', path: '/admin/ops/live', icon: 'analytics', flag: 'OPS_LIVE_TRACKING_ENABLED', routeReady: true },
      { labelKey: 'opsLearner360', path: '/admin/ops/learner-360', icon: 'users', flag: 'OPS_LEARNER_360_ENABLED' },
      { labelKey: 'opsSegments', path: '/admin/ops/segments', icon: 'users', flag: 'OPS_SEGMENTS_ENABLED', routeReady: true },
      { labelKey: 'opsMailboxes', path: '/admin/ops/mailboxes', icon: 'notifications', flag: 'OPS_MAILBOXES_ENABLED', routeReady: true },
      { labelKey: 'opsAutomations', path: '/admin/ops/automations', icon: 'generator', flag: 'OPS_AUTOMATIONS_ENABLED', routeReady: true },
      { labelKey: 'opsInbox', path: '/admin/ops/inbox', icon: 'notifications', flag: 'OPS_INBOX_ENABLED' },
      // Reuses the existing approvals page; only the menu entry is gated.
      { labelKey: 'opsApprovals', path: '/admin/approvals', icon: 'approvals', flag: 'OPS_APPROVALS_ENABLED', routeReady: true },
      { labelKey: 'opsPeopleImport', path: '/admin/people-import', icon: 'users', flag: 'PEOPLE_IMPORT_ENABLED', routeReady: true },
      { labelKey: 'opsCampaigns', path: '/admin/ops/campaigns', icon: 'notifications', flag: 'OPS_CAMPAIGNS_ENABLED', routeReady: true },
      // WG-6: shares the flag of the C2 funnel and heatmap endpoints (OPS_SEGMENTS_ENABLED) with the Segments entry.
      { labelKey: 'opsFunnels', path: '/admin/ops/funnels', icon: 'analytics', flag: 'OPS_SEGMENTS_ENABLED', routeReady: true },
    ],
  },
  {
    key: 'commerce',
    items: [
      { labelKey: 'bundles', path: '/admin/bundles', icon: 'bundles' },
      { labelKey: 'finance', path: '/admin/finance', icon: 'finance' },
      { labelKey: 'pricing', path: '/admin/pricing', icon: 'pricing' },
      { labelKey: 'packages', path: '/admin/packages', icon: 'pricing' },
      { labelKey: 'promoBatch', path: '/admin/promo-codes', icon: 'pricing' },
      // Shown only while PARTNER_REWARDS_ENABLED is on (the claims list answers 404 while it is off; see useEnabledFlags).
      { labelKey: 'partnerRewards', path: '/admin/partner-rewards', icon: 'pricing', flag: 'PARTNER_REWARDS_ENABLED', routeReady: true },
    ],
  },
  {
    key: 'ai',
    items: [
      { labelKey: 'simulationGenerator', path: '/admin/simulations/generate', icon: 'generator' },
      { labelKey: 'simulationScenarios', path: '/admin/simulations/scenarios', icon: 'generator' },
      { labelKey: 'simulationDaily', path: '/admin/simulations/daily', icon: 'generator' },
    ],
  },
  {
    key: 'operations',
    items: [
      { labelKey: 'leaderboardAnalytics', path: '/admin/leaderboard-analytics', icon: 'analytics' },
      { labelKey: 'systemHealth', path: '/admin/system-health', icon: 'health' },
      { labelKey: 'auditLog', path: '/admin/audit-log', icon: 'audit' },
    ],
  },
  {
    key: 'settings',
    items: [
      { labelKey: 'integrations', path: '/admin/integrations', icon: 'integrations' },
      { labelKey: 'featureFlags', path: '/admin/feature-flags', icon: 'flags' },
      { labelKey: 'aiControl', path: '/admin/ai-control', icon: 'integrations' },
      { labelKey: 'aiInsights', path: '/admin/ai-control/insights', icon: 'analytics' },
      // The page shows a notice while ADMIN_COPILOT_WRITE_ENABLED is off (the plans API answers 404).
      { labelKey: 'copilot', path: '/admin/copilot', icon: 'generator', routeReady: true },
      { labelKey: 'staffMfa', path: '/admin/staff-mfa', icon: 'flags' },
      // P06-S2-T13: shown only while the admin_session_list switch is on (it is off by default).
      { labelKey: 'adminSessions', path: '/admin/security/sessions', icon: 'users', flag: 'ADMIN_SESSION_LIST', routeReady: true },
      { labelKey: 'backup', path: '/admin/backup', icon: 'backup' },
      // P27-09: shown only while the ink_story_enabled switch is on (off by default).
      { labelKey: 'inkStories', path: '/admin/ink-stories', icon: 'generator', flag: 'INK_STORY_ENABLED', routeReady: true },
    ],
  },
];
