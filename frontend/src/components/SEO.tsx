import { Helmet } from 'react-helmet-async'
import { useInRouterContext, useLocation } from 'react-router-dom'

/**
 * Path prefixes that must not be indexed (private, account, checkout, auth
 * and admin areas). Single source of truth: no page file sets noindex.
 * A path matches when it equals an entry or starts with the entry plus "/".
 * Public pages (/, /courses, /programs, /pricing, /certificates/verify) must
 * never be added here; SEO.test.tsx fails if they are.
 * shortcut: prefix match only, so nested private paths under a public prefix
 * (for example /programs/:slug/cohorts/...) are not covered; those pages are
 * behind login anyway.
 */
export const NOINDEX_PATHS: readonly string[] = [
  '/admin',
  '/dashboard',
  '/review',
  '/login',
  '/register',
  '/verify-email',
  '/forgot-password',
  '/reset-password',
  '/mfa-verify',
  '/onboarding',
  '/checkout',
  '/profile',
  '/my-learning',
  '/my-path',
  '/skill-tree',
  '/analytics',
  '/notifications',
  '/privacy-center',
  '/learn',
  '/present',
  '/decks',
  '/join',
  '/teach',
  '/simulations/history',
  '/simulations/result',
  '/simulations/dynamic',
]

/**
 * Private lists that match the exact path only, because their children are
 * public (/certificates/verify/:id must stay indexable).
 */
export const NOINDEX_EXACT_PATHS: readonly string[] = ['/certificates', '/badges']

export function isNoindexPath(pathname: string): boolean {
  return (
    NOINDEX_EXACT_PATHS.includes(pathname) ||
    NOINDEX_PATHS.some((p) => pathname === p || pathname.startsWith(`${p}/`))
  )
}

/**
 * Serialise JSON-LD for a script tag. Escapes < > & and U+2028/2029 so text
 * such as "</script>" in a title cannot close the tag.
 */
export function safeJsonLd(data: unknown): string {
  return JSON.stringify(data)
    .replace(/</g, '\\u003c')
    .replace(/>/g, '\\u003e')
    .replace(/&/g, '\\u0026')
    .replace(/\u2028/g, '\\u2028')
    .replace(/\u2029/g, '\\u2029')
}

function useCurrentPath(): string {
  // SEO may render outside a Router (tests, error boundaries).
  const inRouter = useInRouterContext()
  // eslint-disable-next-line react-hooks/rules-of-hooks -- inRouter is stable for a mounted tree
  return inRouter ? useLocation().pathname : ''
}

interface SEOProps {
  title?: string
  description?: string
  image?: string
  url?: string
  lang?: 'ar' | 'en'
  type?: 'website' | 'article' | 'course'
  jsonLd?: Record<string, unknown>
  /** Force noindex on a page that is not in NOINDEX_PATHS (for example the 404 page). */
  noindex?: boolean
}

// Page-specific default meta configurations
export const PAGE_META: Record<string, { title: string; description: string }> = {
  landing: {
    title: 'E-USAM - AI-Powered Learning Platform',
    description: 'Transform your career with gamified courses, AI coaching, and personalized learning paths. Learn in Arabic and English with 55+ expert courses.'
  },
  courses: {
    title: 'Browse Courses',
    description: 'Explore 55+ expert courses across tech, business, marketing, design, and data science. Find the perfect course to advance your career.'
  },
  careers: {
    title: 'Career Paths',
    description: 'Discover personalized career roadmaps with step-by-step learning paths. Find your dream career and track your progress to success.'
  },
  certificates: {
    title: 'My Certificates',
    description: 'View and download your earned certificates. Share your achievements with employers and on social media.'
  },
  badges: {
    title: 'My Badges',
    description: 'Track your achievements and unlock new badges as you progress through your learning journey.'
  },
  leaderboard: {
    title: 'Leaderboard',
    description: 'See top learners and compete with the community. Track your ranking and climb the leaderboard.'
  },
  profile: {
    title: 'Profile',
    description: 'Manage your account settings, preferences, and view your learning progress.'
  },
  myLearning: {
    title: 'My Learning',
    description: 'Track your enrolled courses, progress, and continue learning where you left off.'
  },
  aiCoach: {
    title: 'AI Coach - Masar',
    description: 'Get personalized guidance from Masar, your AI learning assistant. Discover courses and career paths tailored to your goals.'
  },
  about: {
    title: 'About E-USAM',
    description: 'Learn about E-USAM\'s mission to transform education through AI-powered, gamified learning experiences.'
  },
  contact: {
    title: 'Contact Us',
    description: 'Get in touch with the E-USAM team. We\'re here to help with your learning journey.'
  },
  pricing: {
    title: 'Pricing Plans',
    description: 'Choose the right plan for your learning needs. Start free and upgrade as you grow.'
  },
  login: {
    title: 'Sign In',
    description: 'Sign in to your E-USAM account to continue your learning journey.'
  },
  register: {
    title: 'Create Account',
    description: 'Join E-USAM today and start your learning journey. Free courses available.'
  },
  notFound: {
    title: 'Page Not Found',
    description: 'The page you\'re looking for doesn\'t exist. Browse our courses or return to the homepage.'
  }
}

// Generate dynamic OG image URL for courses
export function generateCourseOgImage(_course: {
  title: string
  difficulty?: string
  duration_hours?: number
  category_name?: string
}): string {
  // Use a static fallback for now - dynamic OG image generation would require a backend service
  const baseUrl = 'https://edu.usamif.com'
  return `${baseUrl}/og-course.png`
}

// Generate dynamic OG image URL for career paths
export function generateCareerOgImage(_career: {
  title: string
  difficulty_level?: string
  avg_timeline_months?: number
}): string {
  const baseUrl = 'https://edu.usamif.com'
  return `${baseUrl}/og-career.png`
}

export default function SEO({ 
  title, 
  description, 
  image, 
  url, 
  lang, 
  type = 'website',
  jsonLd,
  noindex: forceNoindex = false,
}: SEOProps) {
  const defaultTitle = 'E-USAM - AI-Powered Learning Platform'
  const defaultDescription = 'Transform your career with gamified courses, AI coaching, and personalized learning paths. Learn in Arabic and English with 55+ expert courses.'
  const defaultImage = '/og-image.jpg'
  const baseUrl = 'https://edu.usamif.com'

  const seoTitle = title ? `${title} | E-USAM` : defaultTitle
  const seoDescription = description || defaultDescription
  const seoImage = image ? (image.startsWith('http') ? image : `${baseUrl}${image}`) : `${baseUrl}${defaultImage}`
  const currentPath = useCurrentPath()
  const seoUrl = `${baseUrl}${url ?? (currentPath === '/' ? '' : currentPath)}`
  const noindex = forceNoindex || isNoindexPath(currentPath)

  return (
    <Helmet>
      {lang && <html lang={lang} dir={lang === 'ar' ? 'rtl' : 'ltr'} />}
      <title>{seoTitle}</title>
      <meta name="description" content={seoDescription} />
      
      {/* Robots meta for SEO control */}
      <meta name="robots" content={noindex ? 'noindex, nofollow' : 'index, follow'} />
      
      {/* Open Graph */}
      <meta property="og:title" content={seoTitle} />
      <meta property="og:description" content={seoDescription} />
      <meta property="og:image" content={seoImage} />
      <meta property="og:image:width" content="1200" />
      <meta property="og:image:height" content="630" />
      <meta property="og:image:alt" content={seoTitle} />
      <meta property="og:url" content={seoUrl} />
      <meta property="og:type" content={type} />
      <meta property="og:site_name" content="E-USAM" />
      <meta property="og:locale" content={lang === 'ar' ? 'ar_EG' : 'en_US'} />

      {/* Twitter */}
      <meta name="twitter:card" content="summary_large_image" />
      <meta name="twitter:title" content={seoTitle} />
      <meta name="twitter:description" content={seoDescription} />
      <meta name="twitter:image" content={seoImage} />
      <meta name="twitter:image:alt" content={seoTitle} />

      {/* Canonical URL */}
      <link rel="canonical" href={seoUrl} />

      {/* JSON-LD Structured Data */}
      {jsonLd && (
        <script type="application/ld+json">
          {safeJsonLd(jsonLd)}
        </script>
      )}
    </Helmet>
  )
}

export function buildCourseJsonLd(course: {
  title: string
  /** Whole-number EGP base price; null/undefined for free courses. */
  base_price_egp?: number | null
  description?: string
  slug: string
  difficulty?: string
  duration_hours?: number
  average_rating?: number
  /** Number of reviews behind average_rating; 0 or missing omits the rating. */
  review_count?: number
  enrollment_count?: number
  instructor_name?: string
}) {
  return {
    '@context': 'https://schema.org',
    '@type': 'Course',
    name: course.title,
    description: course.description || '',
    url: `https://edu.usamif.com/courses/${course.slug}`,
    provider: {
      '@type': 'Organization',
      name: 'E-USAM',
      url: 'https://edu.usamif.com',
    },
    ...(course.instructor_name && {
      instructor: {
        '@type': 'Person',
        name: course.instructor_name,
      },
    }),
    ...(course.difficulty && {
      educationalLevel: course.difficulty,
    }),
    ...(course.duration_hours && {
      timeRequired: `PT${course.duration_hours}H`,
    }),
    // No rating block without real reviews: enrollment_count is not a review count.
    ...(course.average_rating && course.average_rating > 0 && course.review_count && course.review_count > 0 && {
      aggregateRating: {
        '@type': 'AggregateRating',
        ratingValue: course.average_rating,
        ratingCount: course.review_count,
      },
    }),
    offers: {
      '@type': 'Offer',
      // The canonical EGP base price (whole number); '0' only for free courses.
      price: String(course.base_price_egp ?? 0),
      priceCurrency: 'EGP',
      availability: 'https://schema.org/InStock',
    },
    inLanguage: ['ar', 'en'],
  }
}

export function buildOrganizationJsonLd() {
  return {
    '@context': 'https://schema.org',
    '@type': 'Organization',
    name: 'E-USAM',
    url: 'https://edu.usamif.com',
    description: 'AI-powered learning platform with gamified courses and personalized learning paths',
    sameAs: [],
  }
}

export function buildWebSiteJsonLd() {
  return {
    '@context': 'https://schema.org',
    '@type': 'WebSite',
    name: 'E-USAM',
    url: 'https://edu.usamif.com',
    potentialAction: {
      '@type': 'SearchAction',
      target: 'https://edu.usamif.com/courses?q={search_term_string}',
      'query-input': 'required name=search_term_string',
    },
  }
}