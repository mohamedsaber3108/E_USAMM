import { Helmet } from 'react-helmet-async'

interface SEOProps {
  title?: string
  description?: string
  image?: string
  url?: string
  lang?: 'ar' | 'en'
  type?: 'website' | 'article' | 'course'
  jsonLd?: Record<string, unknown>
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
export function generateCourseOgImage(course: {
  title: string
  difficulty?: string
  duration_hours?: number
  category_name?: string
}): string {
  // Use a static fallback for now - dynamic OG image generation would require a backend service
  // In production, you could use a service like Cloudinary, Vercel OG, or a custom endpoint
  const baseUrl = 'https://edu.usamif.com'
  const encodedTitle = encodeURIComponent(course.title.slice(0, 50))
  
  // For now, return the default OG image
  // TODO: Implement dynamic OG image generation endpoint
  return `${baseUrl}/api/og/course?title=${encodedTitle}&difficulty=${course.difficulty || 'beginner'}&duration=${course.duration_hours || 0}&category=${encodeURIComponent(course.category_name || '')}`
}

// Generate dynamic OG image URL for career paths
export function generateCareerOgImage(career: {
  title: string
  difficulty_level?: string
  avg_timeline_months?: number
}): string {
  const baseUrl = 'https://edu.usamif.com'
  // For now, return the default OG image
  // TODO: Implement dynamic OG image generation endpoint
  return `${baseUrl}/api/og/career?title=${encodeURIComponent(career.title)}&level=${career.difficulty_level || 'beginner'}&months=${career.avg_timeline_months || 0}`
}

export default function SEO({ 
  title, 
  description, 
  image, 
  url, 
  lang, 
  type = 'website',
  jsonLd 
}: SEOProps) {
  const defaultTitle = 'E-USAM - AI-Powered Learning Platform'
  const defaultDescription = 'Transform your career with gamified courses, AI coaching, and personalized learning paths. Learn in Arabic and English with 55+ expert courses.'
  const defaultImage = '/og-image.jpg'
  const baseUrl = 'https://edu.usamif.com'

  const seoTitle = title ? `${title} | E-USAM` : defaultTitle
  const seoDescription = description || defaultDescription
  const seoImage = image ? (image.startsWith('http') ? image : `${baseUrl}${image}`) : `${baseUrl}${defaultImage}`
  const seoUrl = url ? `${baseUrl}${url}` : baseUrl

  return (
    <Helmet>
      {lang && <html lang={lang} dir={lang === 'ar' ? 'rtl' : 'ltr'} />}
      <title>{seoTitle}</title>
      <meta name="description" content={seoDescription} />
      
      {/* Robots meta for SEO control */}
      <meta name="robots" content="index, follow" />
      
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
          {JSON.stringify(jsonLd)}
        </script>
      )}
    </Helmet>
  )
}

export function buildCourseJsonLd(course: {
  title: string
  description?: string
  slug: string
  difficulty?: string
  duration_hours?: number
  average_rating?: number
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
    ...(course.average_rating && course.average_rating > 0 && {
      aggregateRating: {
        '@type': 'AggregateRating',
        ratingValue: course.average_rating,
        ratingCount: course.enrollment_count || 1,
      },
    }),
    offers: {
      '@type': 'Offer',
      price: '0',
      priceCurrency: 'USD',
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