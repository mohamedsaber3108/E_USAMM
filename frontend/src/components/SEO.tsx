import { Helmet } from 'react-helmet-async'

interface SEOProps {
  title?: string
  description?: string
  image?: string
  url?: string
}

/**
 * SEO component for managing page-specific meta tags.
 * Use this on each page to set appropriate SEO metadata.
 */
export default function SEO({ title, description, image, url }: SEOProps) {
  const defaultTitle = 'E-USAM - Career & Learning Platform'
  const defaultDescription = 'Transform your career with AI-powered learning. Gamified courses, AI coaching, and personalized learning paths.'
  const defaultImage = '/og-image.jpg'
  const baseUrl = 'https://eusam.com'

  const seoTitle = title ? `${title} | E-USAM` : defaultTitle
  const seoDescription = description || defaultDescription
  const seoImage = image || defaultImage
  const seoUrl = url ? `${baseUrl}${url}` : baseUrl

  return (
    <Helmet>
      <title>{seoTitle}</title>
      <meta name="description" content={seoDescription} />
      
      {/* Open Graph */}
      <meta property="og:title" content={seoTitle} />
      <meta property="og:description" content={seoDescription} />
      <meta property="og:image" content={seoImage} />
      <meta property="og:url" content={seoUrl} />
      
      {/* Twitter */}
      <meta name="twitter:title" content={seoTitle} />
      <meta name="twitter:description" content={seoDescription} />
      <meta name="twitter:image" content={seoImage} />
      
      {/* Canonical URL */}
      <link rel="canonical" href={seoUrl} />
    </Helmet>
  )
}