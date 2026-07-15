import { Helmet } from 'react-helmet-async'

interface SEOProps {
  title?: string
  description?: string
  image?: string
  url?: string
  lang?: 'ar' | 'en'
  jsonLd?: Record<string, unknown>
}

export default function SEO({ title, description, image, url, lang, jsonLd }: SEOProps) {
  const defaultTitle = 'E-USAM - Career & Learning Platform'
  const defaultDescription = 'Transform your career with AI-powered learning. Gamified courses, AI coaching, and personalized learning paths.'
  const defaultImage = '/og-image.jpg'
  const baseUrl = 'https://edu.usamif.com'

  const seoTitle = title ? `${title} | E-USAM` : defaultTitle
  const seoDescription = description || defaultDescription
  const seoImage = image || defaultImage
  const seoUrl = url ? `${baseUrl}${url}` : baseUrl

  return (
    <Helmet>
      {lang && <html lang={lang} dir={lang === 'ar' ? 'rtl' : 'ltr'} />}
      <title>{seoTitle}</title>
      <meta name="description" content={seoDescription} />

      {/* Open Graph */}
      <meta property="og:title" content={seoTitle} />
      <meta property="og:description" content={seoDescription} />
      <meta property="og:image" content={seoImage} />
      <meta property="og:url" content={seoUrl} />
      <meta property="og:type" content="website" />
      <meta property="og:site_name" content="E-USAM" />

      {/* Twitter */}
      <meta name="twitter:card" content="summary_large_image" />
      <meta name="twitter:title" content={seoTitle} />
      <meta name="twitter:description" content={seoDescription} />
      <meta name="twitter:image" content={seoImage} />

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