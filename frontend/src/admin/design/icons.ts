import {
  Activity, Award, BarChart3, Bell, BookOpen, CheckCircle2, Compass, Zap, DatabaseBackup, Flag, Library, Map as MapIcon,
  LayoutDashboard, Package, Plug, ScrollText, ShieldCheck, Sparkles, Tag, Trophy, Users, Wallet,
  type LucideIcon,
} from 'lucide-react';

import type { AdminIconName } from './navConfig';

export const ADMIN_ICONS: Record<AdminIconName, LucideIcon> = {
  dashboard: LayoutDashboard,
  courses: BookOpen,
  bundles: Package,
  learningPaths: Compass,
  roadmaps: MapIcon,
  knowledge: Library,
  challenges: Trophy,
  certificates: Award,
  standards: ShieldCheck,
  users: Users,
  notifications: Bell,
  finance: Wallet,
  pricing: Tag,
  generator: Sparkles,
  analytics: BarChart3,
  health: Activity,
  audit: ScrollText,
  integrations: Plug,
  flags: Flag,
  backup: DatabaseBackup,
  approvals: CheckCircle2,
  xp: Zap,
};
