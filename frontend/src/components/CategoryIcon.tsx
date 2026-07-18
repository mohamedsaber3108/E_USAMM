import { motion, type Variants } from 'framer-motion';

/**
 * Animation variants for category icons
 * - rest: default state
 * - hover: animated state with scale and wiggle effect
 */
const iconVariants: Variants = {
  rest: { scale: 1, rotate: 0 },
  hover: {
    scale: 1.15,
    rotate: [0, -5, 5, 0],
    transition: { duration: 0.4, ease: 'easeInOut' as const }
  }
};

/**
 * Category slug type for type-safe icon mapping
 */
export type CategorySlug =
  | 'business'
  | 'programming'
  | 'data-science'
  | 'design'
  | 'marketing'
  | 'ai-ml'
  | 'leadership'
  | 'languages'
  | 'finance'
  | 'productivity'
  | 'career'
  | 'default';

/**
 * Icon component props
 */
interface CategoryIconProps {
  type: CategorySlug | string;
  className?: string;
  size?: number;
}

/**
 * Business Icon - Briefcase
 */
function BusinessIcon({ size = 24 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M21 13.255A23.931 23.931 0 0112 15c-3.183 0-6.22-.62-9-1.745M16 6V4a2 2 0 00-2-2h-4a2 2 0 00-2 2v2m4 6h.01M5 20h14a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
    </svg>
  );
}

/**
 * Programming Icon - Code brackets
 */
function ProgrammingIcon({ size = 24 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4" />
    </svg>
  );
}

/**
 * Data Science Icon - Chart bars
 */
function DataScienceIcon({ size = 24 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
    </svg>
  );
}

/**
 * Design Icon - Palette/brush
 */
function DesignIcon({ size = 24 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M7 21a4 4 0 01-4-4V5a2 2 0 012-2h4a2 2 0 012 2v12a4 4 0 01-4 4zm0 0h12a2 2 0 002-2v-4a2 2 0 00-2-2h-2.343M11 7.343l1.657-1.657a2 2 0 012.828 0l2.829 2.829a2 2 0 010 2.828l-8.486 8.485M7 17h.01" />
    </svg>
  );
}

/**
 * Marketing Icon - Megaphone
 */
function MarketingIcon({ size = 24 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M11 5.882V19.24a1.76 1.76 0 01-3.417.592l-2.147-6.15M18 13a3 3 0 100-6M5.436 13.683A4.001 4.001 0 017 6h1.832c4.1 0 7.625-1.234 9.168-3v14c-1.543-1.766-5.067-3-9.168-3H7a3.988 3.988 0 01-1.564-.317z" />
    </svg>
  );
}

/**
 * AI/ML Icon - Brain/lightbulb
 */
function AIMLIcon({ size = 24 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
    </svg>
  );
}

/**
 * Leadership Icon - Team/people
 */
function LeadershipIcon({ size = 24 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
    </svg>
  );
}

/**
 * Languages Icon - Globe
 */
function LanguagesIcon({ size = 24 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M3.055 11H5a2 2 0 012 2v1a2 2 0 002 2 2 2 0 012 2v2.945M8 3.935V5.5A2.5 2.5 0 0010.5 8h.5a2 2 0 012 2 2 2 0 104 0 2 2 0 012-2h1.064M15 20.488V18a2 2 0 012-2h3.064M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
    </svg>
  );
}

/**
 * Finance Icon - Currency/coins
 */
function FinanceIcon({ size = 24 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
    </svg>
  );
}

/**
 * Productivity Icon - Lightning bolt
 */
function ProductivityIcon({ size = 24 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M13 10V3L4 14h7v7l9-11h-7z" />
    </svg>
  );
}

/**
 * Career Icon - Graduation cap / path
 */
function CareerIcon({ size = 24 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M12 14l9-5-9-5-9 5 9 5zm0 0l6.16-3.422a12.083 12.083 0 01.665 6.479A11.952 11.952 0 0012 20.055a11.952 11.952 0 00-6.824-2.998 12.078 12.078 0 01.665-6.479L12 14zm-4 6v-7.5l4-2.222" />
    </svg>
  );
}

/**
 * Default Icon - Book/learning
 */
function DefaultIcon({ size = 24 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.5}
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" />
    </svg>
  );
}

/**
 * Map category slugs to their corresponding icon components
 */
const iconMap: Record<string, React.FC<{ size?: number }>> = {
  business: BusinessIcon,
  'business-management': BusinessIcon,
  'business-administration': BusinessIcon,
  entrepreneurship: BusinessIcon,
  management: BusinessIcon,
  
  programming: ProgrammingIcon,
  'software-development': ProgrammingIcon,
  'web-development': ProgrammingIcon,
  'mobile-development': ProgrammingIcon,
  coding: ProgrammingIcon,
  'full-stack': ProgrammingIcon,
  frontend: ProgrammingIcon,
  backend: ProgrammingIcon,
  
  'data-science': DataScienceIcon,
  'data-analysis': DataScienceIcon,
  analytics: DataScienceIcon,
  'machine-learning': DataScienceIcon,
  'data-engineering': DataScienceIcon,
  statistics: DataScienceIcon,
  
  design: DesignIcon,
  'ui-design': DesignIcon,
  'ux-design': DesignIcon,
  'graphic-design': DesignIcon,
  'ui-ux': DesignIcon,
  'product-design': DesignIcon,
  
  marketing: MarketingIcon,
  'digital-marketing': MarketingIcon,
  'content-marketing': MarketingIcon,
  'social-media': MarketingIcon,
  branding: MarketingIcon,
  seo: MarketingIcon,
  
  'ai-ml': AIMLIcon,
  'artificial-intelligence': AIMLIcon,
  'machine-learning-ai': AIMLIcon,
  'deep-learning': AIMLIcon,
  'ai-coach': AIMLIcon,
  
  leadership: LeadershipIcon,
  'soft-skills': LeadershipIcon,
  'team-management': LeadershipIcon,
  communication: LeadershipIcon,
  'project-management': LeadershipIcon,
  
  languages: LanguagesIcon,
  'english': LanguagesIcon,
  'arabic': LanguagesIcon,
  'language-learning': LanguagesIcon,
  translation: LanguagesIcon,
  
  finance: FinanceIcon,
  accounting: FinanceIcon,
  'financial-analysis': FinanceIcon,
  investment: FinanceIcon,
  banking: FinanceIcon,
  
  productivity: ProductivityIcon,
  'time-management': ProductivityIcon,
  'personal-development': ProductivityIcon,
  efficiency: ProductivityIcon,
  
  career: CareerIcon,
  'career-development': CareerIcon,
  'professional-skills': CareerIcon,
  'career-path': CareerIcon,
};

/**
 * Color configurations for each category type
 * Includes background, text, border, and hover states for light/dark modes
 */
export const categoryColors: Record<string, { bg: string; text: string; border: string; hover: string }> = {
  business: {
    bg: 'bg-teal-50 dark:bg-teal-900/20',
    text: 'text-teal-700 dark:text-teal-300',
    border: 'border-teal-200/60 dark:border-teal-800/50',
    hover: 'hover:bg-teal-100/80 dark:hover:bg-teal-900/30 hover:border-teal-300 dark:hover:border-teal-700',
  },
  programming: {
    bg: 'bg-blue-50 dark:bg-blue-900/20',
    text: 'text-blue-700 dark:text-blue-300',
    border: 'border-blue-200/60 dark:border-blue-800/50',
    hover: 'hover:bg-blue-100/80 dark:hover:bg-blue-900/30 hover:border-blue-300 dark:hover:border-blue-700',
  },
  'data-science': {
    bg: 'bg-violet-50 dark:bg-violet-900/20',
    text: 'text-violet-700 dark:text-violet-300',
    border: 'border-violet-200/60 dark:border-violet-800/50',
    hover: 'hover:bg-violet-100/80 dark:hover:bg-violet-900/30 hover:border-violet-300 dark:hover:border-violet-700',
  },
  design: {
    bg: 'bg-pink-50 dark:bg-pink-900/20',
    text: 'text-pink-700 dark:text-pink-300',
    border: 'border-pink-200/60 dark:border-pink-800/50',
    hover: 'hover:bg-pink-100/80 dark:hover:bg-pink-900/30 hover:border-pink-300 dark:hover:border-pink-700',
  },
  marketing: {
    bg: 'bg-amber-50 dark:bg-amber-900/20',
    text: 'text-amber-700 dark:text-amber-300',
    border: 'border-amber-200/60 dark:border-amber-800/50',
    hover: 'hover:bg-amber-100/80 dark:hover:bg-amber-900/30 hover:border-amber-300 dark:hover:border-amber-700',
  },
  'ai-ml': {
    bg: 'bg-rose-50 dark:bg-rose-900/20',
    text: 'text-rose-700 dark:text-rose-300',
    border: 'border-rose-200/60 dark:border-rose-800/50',
    hover: 'hover:bg-rose-100/80 dark:hover:bg-rose-900/30 hover:border-rose-300 dark:hover:border-rose-700',
  },
  leadership: {
    bg: 'bg-emerald-50 dark:bg-emerald-900/20',
    text: 'text-emerald-700 dark:text-emerald-300',
    border: 'border-emerald-200/60 dark:border-emerald-800/50',
    hover: 'hover:bg-emerald-100/80 dark:hover:bg-emerald-900/30 hover:border-emerald-300 dark:hover:border-emerald-700',
  },
  languages: {
    bg: 'bg-orange-50 dark:bg-orange-900/20',
    text: 'text-orange-700 dark:text-orange-300',
    border: 'border-orange-200/60 dark:border-orange-800/50',
    hover: 'hover:bg-orange-100/80 dark:hover:bg-orange-900/30 hover:border-orange-300 dark:hover:border-orange-700',
  },
  finance: {
    bg: 'bg-cyan-50 dark:bg-cyan-900/20',
    text: 'text-cyan-700 dark:text-cyan-300',
    border: 'border-cyan-200/60 dark:border-cyan-800/50',
    hover: 'hover:bg-cyan-100/80 dark:hover:bg-cyan-900/30 hover:border-cyan-300 dark:hover:border-cyan-700',
  },
  productivity: {
    bg: 'bg-indigo-50 dark:bg-indigo-900/20',
    text: 'text-indigo-700 dark:text-indigo-300',
    border: 'border-indigo-200/60 dark:border-indigo-800/50',
    hover: 'hover:bg-indigo-100/80 dark:hover:bg-indigo-900/30 hover:border-indigo-300 dark:hover:border-indigo-700',
  },
  career: {
    bg: 'bg-sky-50 dark:bg-sky-900/20',
    text: 'text-sky-700 dark:text-sky-300',
    border: 'border-sky-200/60 dark:border-sky-800/50',
    hover: 'hover:bg-sky-100/80 dark:hover:bg-sky-900/30 hover:border-sky-300 dark:hover:border-sky-700',
  },
  default: {
    bg: 'bg-slate-50 dark:bg-slate-900/20',
    text: 'text-slate-700 dark:text-slate-300',
    border: 'border-slate-200/60 dark:border-slate-800/50',
    hover: 'hover:bg-slate-100/80 dark:hover:bg-slate-900/30 hover:border-slate-300 dark:hover:border-slate-700',
  },
};

/**
 * Get the category type from a slug or name
 * Normalizes various naming conventions to the standard category type
 */
export function getCategoryType(slugOrName: string): string {
  const normalized = slugOrName.toLowerCase().replace(/\s+/g, '-').replace(/_/g, '-');
  
  // Direct match
  if (iconMap[normalized]) {
    return normalized;
  }
  
  // Check if it's a known alias
  for (const [key] of Object.entries(iconMap)) {
    if (normalized.includes(key) || key.includes(normalized)) {
      return key;
    }
  }
  
  return 'default';
}

/**
 * Get color configuration for a category
 */
export function getCategoryColors(slugOrName: string) {
  const type = getCategoryType(slugOrName);
  return categoryColors[type] || categoryColors.default;
}

/**
 * Animated Category Icon Component
 * 
 * Renders an animated icon for a given category type.
 * Uses Framer Motion for smooth hover animations.
 * 
 * @example
 * ```tsx
 * <CategoryIcon type="programming" size={20} />
 * <CategoryIcon type="data-science" className="text-violet-500" />
 * ```
 */
export function CategoryIcon({ type, className = '', size = 24 }: CategoryIconProps) {
  const normalizedType = type.toLowerCase().replace(/\s+/g, '-').replace(/_/g, '-');
  const Icon = iconMap[normalizedType] || DefaultIcon;
  
  return (
    <motion.div
      variants={iconVariants}
      initial="rest"
      whileHover="hover"
      className={`inline-flex items-center justify-center ${className}`}
    >
      <Icon size={size} />
    </motion.div>
  );
}

/**
 * Category Icon with Background
 * 
 * Renders the icon with a colored background circle
 * 
 * @example
 * ```tsx
 * <CategoryIconWithBg type="programming" size={40} />
 * ```
 */
export function CategoryIconWithBg({ type, className = '', size = 40 }: CategoryIconProps) {
  const colors = getCategoryColors(type);
  const iconSize = Math.floor(size * 0.5);
  
  return (
    <motion.div
      variants={iconVariants}
      initial="rest"
      whileHover="hover"
      className={`inline-flex items-center justify-center rounded-xl ${colors.bg} ${className}`}
      style={{ width: size, height: size }}
    >
      <CategoryIcon type={type} size={iconSize} className={colors.text} />
    </motion.div>
  );
}

export default CategoryIcon;