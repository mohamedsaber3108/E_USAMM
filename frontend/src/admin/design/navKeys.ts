/**
 * Static i18n keys for the admin menu and palette (AR4). Written out in full, so the keys can be
 * searched and checked, instead of built with a template string. navConfig.test covers every item.
 */
export const NAV_GROUP_KEYS: Record<string, string> = {
  overview: 'adminNav.groups.overview',
  learningContent: 'adminNav.groups.learningContent',
  usersAccess: 'adminNav.groups.usersAccess',
  commerce: 'adminNav.groups.commerce',
  ai: 'adminNav.groups.ai',
  operations: 'adminNav.groups.operations',
  learnerOps: 'adminNav.groups.learnerOps',
  settings: 'adminNav.groups.settings',
};

export const NAV_ITEM_KEYS: Record<string, string> = {
  dashboard: 'adminNav.items.dashboard',
  courses: 'adminNav.items.courses',
  bundles: 'adminNav.items.bundles',
  learningPaths: 'adminNav.items.learningPaths',
  roadmaps: 'adminNav.items.roadmaps',
  knowledge: 'adminNav.items.knowledge',
  challenges: 'adminNav.items.challenges',
  certificates: 'adminNav.items.certificates',
  users: 'adminNav.items.users',
  notifications: 'adminNav.items.notifications',
  finance: 'adminNav.items.finance',
  pricing: 'adminNav.items.pricing',
  packages: 'adminNav.items.packages',
  promoBatch: 'adminNav.items.promoBatch',
  simulationGenerator: 'adminNav.items.simulationGenerator',
  contentStandards: 'adminNav.items.contentStandards',
  practiceTemplates: 'adminNav.items.practiceTemplates',
  programs: 'adminNav.items.programs',
  masarPrograms: 'adminNav.items.masarPrograms',
  cohortDashboard: 'adminNav.items.cohortDashboard',
  programBuilder: 'adminNav.items.programBuilder',
  simulationScenarios: 'adminNav.items.simulationScenarios',
  simulationDaily: 'adminNav.items.simulationDaily',
  leaderboardAnalytics: 'adminNav.items.leaderboardAnalytics',
  systemHealth: 'adminNav.items.systemHealth',
  auditLog: 'adminNav.items.auditLog',
  integrations: 'adminNav.items.integrations',
  featureFlags: 'adminNav.items.featureFlags',
  aiControl: 'adminNav.items.aiControl',
  aiInsights: 'adminNav.items.aiInsights',
  staffMfa: 'adminNav.items.staffMfa',
  adminSessions: 'adminNav.items.adminSessions',
  approvals: 'adminNav.items.approvals',
  xpRules: 'adminNav.items.xpRules',
  backup: 'adminNav.items.backup',
  inkStories: 'adminNav.items.inkStories',
  copilot: 'adminCopilot.nav.admin', // text in i18n/modules/admin-copilot.*.json
  partnerRewards: 'partnerRewards.nav.admin', // text in i18n/modules/partner-rewards.*.json
  inbox: 'adminNav.items.inbox',
  discussionsModeration: 'adminNav.items.discussionsModeration',
  opsLive: 'adminNav.items.opsLive',
  opsLearner360: 'adminNav.items.opsLearner360',
  opsSegments: 'adminNav.items.opsSegments',
  opsMailboxes: 'adminNav.items.opsMailboxes',
  opsAutomations: 'adminNav.items.opsAutomations',
  opsInbox: 'adminNav.items.opsInbox',
  opsApprovals: 'adminNav.items.opsApprovals',
  opsPeopleImport: 'adminNav.items.opsPeopleImport',
  opsCampaigns: 'adminNav.items.opsCampaigns',
  opsFunnels: 'adminNav.items.opsFunnels',
  gradingQueue: 'adminNav.items.gradingQueue',
  certApproval: 'adminNav.items.certApproval',
  certOverview: 'adminNav.items.certOverview',
  decks: 'adminNav.items.decks',
  accessRoles: 'adminNav.items.accessRoles',
  accessDirectory: 'adminNav.items.accessDirectory',
  accessExport: 'adminNav.items.accessExport',
};

export const ENV_LABEL_KEYS = {
  production: 'adminNav.env.production',
  staging: 'adminNav.env.staging',
  development: 'adminNav.env.development',
} as const;

export const ENV_HELP_KEYS = {
  production: 'adminShell.envHelp.production',
  staging: 'adminShell.envHelp.staging',
  development: 'adminShell.envHelp.development',
} as const;
