/**
 * Feature catalogue — the single source of truth for the platform's
 * user-facing capabilities, used by:
 *   - the public /features (Explore) page
 *   - the "Solutions"/discovery surfaces
 *   - the USAM Master integration catalogue (USAM-MASTER-FEATURE-LINKS.md + .json)
 *
 * Everything here maps to a REAL implemented route (see frontend/src/App.tsx).
 * i18n keys resolve against src/i18n/{en,ar}.json under `features.items.*`.
 *
 * `status`:
 *   'live'        fully implemented and usable
 *   'beta'        usable but limited / newer
 *   'partial'     implemented but with a known gap (documented in `limitation`)
 * `access`:
 *   'public'      works logged-out
 *   'auth'        requires sign-in (ProtectedRoute) — deep link survives login
 *   'admin'       staff-only (NOT surfaced to the Master site)
 */

import type { LucideIcon } from 'lucide-react';
import {
  BookOpen, Dumbbell, Gamepad2, Compass, Package, Trophy, Award,
  Library, LineChart, Layers, GraduationCap, Target,
} from 'lucide-react';

export type FeatureStatus = 'live' | 'beta' | 'partial';
export type FeatureAccess = 'public' | 'auth' | 'admin';
export type FeatureCategory = 'learn' | 'practice' | 'guidance' | 'progress' | 'discover';

export interface CatalogFeature {
  /** stable, kebab-case id — do not rename once published to the Master site */
  id: string;
  icon: LucideIcon;
  category: FeatureCategory;
  /** public overview page on the platform (always a Features deep section or real page) */
  overviewRoute: string;
  /** direct application / deep-link route to actually use the feature */
  appRoute: string;
  access: FeatureAccess;
  status: FeatureStatus;
  /** related feature ids */
  related: string[];
  /** i18n key base: features.items.<id>.{name,desc} (EN+AR) */
  i18nKey: string;
  /** honest limitation note when status !== 'live' */
  limitation?: string;
}

export const FEATURE_CATALOG: CatalogFeature[] = [
  {
    id: 'courses',
    icon: BookOpen,
    category: 'learn',
    overviewRoute: '/features#courses',
    appRoute: '/courses',
    access: 'public',
    status: 'live',
    related: ['bundles', 'roadmaps', 'certificates'],
    i18nKey: 'courses',
  },
  {
    id: 'practice',
    icon: Dumbbell,
    category: 'practice',
    overviewRoute: '/features#practice',
    appRoute: '/practice',
    access: 'public', // browsing is public; submitting requires sign-in
    status: 'live',
    related: ['courses', 'simulations', 'ai-coach'],
    i18nKey: 'practice',
    limitation: 'Browsing problems is public; submitting an answer for AI evaluation requires sign-in.',
  },
  {
    id: 'simulations',
    icon: Gamepad2,
    category: 'practice',
    overviewRoute: '/features#simulations',
    appRoute: '/simulations',
    access: 'public', // catalog public; starting a run requires sign-in
    status: 'live',
    related: ['practice', 'courses'],
    i18nKey: 'simulations',
    limitation: 'The simulation catalog is public; starting a session requires sign-in.',
  },
  {
    id: 'ai-coach',
    icon: Compass,
    category: 'guidance',
    overviewRoute: '/features#ai-coach',
    appRoute: '/ai-coach',
    access: 'public',
    status: 'live',
    related: ['courses', 'roadmaps', 'practice'],
    i18nKey: 'aiCoach',
  },
  {
    id: 'roadmaps',
    icon: Target,
    category: 'guidance',
    overviewRoute: '/features#roadmaps',
    appRoute: '/careers',
    access: 'public',
    status: 'live',
    related: ['learning-paths', 'courses'],
    i18nKey: 'roadmaps',
  },
  {
    id: 'learning-paths',
    icon: Layers,
    category: 'learn',
    overviewRoute: '/features#learning-paths',
    appRoute: '/learning-paths',
    access: 'public',
    status: 'live',
    related: ['roadmaps', 'courses'],
    i18nKey: 'learningPaths',
  },
  {
    id: 'bundles',
    icon: Package,
    category: 'learn',
    overviewRoute: '/features#bundles',
    appRoute: '/bundles',
    access: 'public',
    status: 'partial',
    related: ['courses'],
    i18nKey: 'bundles',
    limitation: 'Browsing/purchase intent works; online card payment gateways (Stripe/Paymob/Fawry) are not yet live — manual/offline settlement only.',
  },
  {
    id: 'gamification',
    icon: Trophy,
    category: 'progress',
    overviewRoute: '/features#gamification',
    appRoute: '/leaderboard',
    access: 'public',
    status: 'live',
    related: ['challenges', 'badges'],
    i18nKey: 'gamification',
  },
  {
    id: 'certificates',
    icon: Award,
    category: 'progress',
    overviewRoute: '/features#certificates',
    appRoute: '/certificates',
    access: 'public',
    status: 'live',
    related: ['courses'],
    i18nKey: 'certificates',
  },
  {
    id: 'knowledge-library',
    icon: Library,
    category: 'discover',
    overviewRoute: '/features#knowledge-library',
    appRoute: '/knowledge',
    access: 'public',
    status: 'live',
    related: ['courses'],
    i18nKey: 'knowledge',
  },
  {
    id: 'analytics',
    icon: LineChart,
    category: 'progress',
    overviewRoute: '/features#analytics',
    appRoute: '/analytics',
    access: 'auth',
    status: 'live',
    related: ['gamification'],
    i18nKey: 'analytics',
  },
  {
    id: 'my-learning',
    icon: GraduationCap,
    category: 'progress',
    overviewRoute: '/features#my-learning',
    appRoute: '/my-learning',
    access: 'auth',
    status: 'live',
    related: ['courses', 'certificates'],
    i18nKey: 'myLearning',
  },
];

export const FEATURE_CATEGORIES: { id: FeatureCategory; i18nKey: string }[] = [
  { id: 'learn', i18nKey: 'learn' },
  { id: 'practice', i18nKey: 'practice' },
  { id: 'guidance', i18nKey: 'guidance' },
  { id: 'progress', i18nKey: 'progress' },
  { id: 'discover', i18nKey: 'discover' },
];

export function featuresByCategory(category: FeatureCategory): CatalogFeature[] {
  return FEATURE_CATALOG.filter((f) => f.category === category);
}

export function getFeature(id: string): CatalogFeature | undefined {
  return FEATURE_CATALOG.find((f) => f.id === id);
}
