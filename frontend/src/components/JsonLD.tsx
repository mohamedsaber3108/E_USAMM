/**
 * JsonLD Component - Injects structured data for SEO
 * Renders a script tag with JSON-LD data for search engines
 */

import { safeJsonLd } from './SEO';

interface JsonLDProps {
  data: Record<string, any>;
}

export function JsonLD({ data }: JsonLDProps) {
  return (
    <script
      type="application/ld+json"
      dangerouslySetInnerHTML={{ __html: safeJsonLd(data) }}
    />
  );
}

// Helper function to generate Course structured data
export function generateCourseJsonLD(course: {
  title: string;
  slug: string;
  description?: string;
  meta_description?: string;
  thumbnail?: string;
  difficulty?: string;
  duration_hours?: number;
  language?: string;
  category_name?: string;
  instructor_name?: string;
  average_rating?: number;
  review_count?: number;
  learning_outcomes?: string[];
}, domain: string = 'https://edu.usamif.com') {
  const jsonLD: Record<string, any> = {
    "@context": "https://schema.org",
    "@type": "Course",
    "name": course.title,
    "description": course.meta_description || course.description?.slice(0, 500) || '',
    "url": `${domain}/courses/${course.slug}`,
    "provider": {
      "@type": "Organization",
      "name": "E-USAM",
      "url": domain,
    },
  };

  if (course.thumbnail) {
    jsonLD.image = course.thumbnail.startsWith('http') 
      ? course.thumbnail 
      : `${domain}${course.thumbnail}`;
  }

  if (course.difficulty) {
    jsonLD.educationalLevel = course.difficulty;
  }

  if (course.duration_hours) {
    jsonLD.timeRequired = `PT${course.duration_hours}H`;
  }

  if (course.language) {
    jsonLD.inLanguage = course.language;
  }

  if (course.category_name) {
    jsonLD.about = {
      "@type": "Thing",
      "name": course.category_name,
    };
  }

  if (course.instructor_name) {
    jsonLD.instructor = [
      {
        "@type": "Person",
        "name": course.instructor_name,
      }
    ];
  }

  if (course.average_rating && course.average_rating > 0) {
    jsonLD.aggregateRating = {
      "@type": "AggregateRating",
      "ratingValue": course.average_rating.toString(),
      "ratingCount": course.review_count || 0,
      "bestRating": "5",
      "worstRating": "1",
    };
  }

  if (course.learning_outcomes && course.learning_outcomes.length > 0) {
    jsonLD.learningOutcomes = course.learning_outcomes;
  }

  return jsonLD;
}

// Organization structured data
export function generateOrganizationJsonLD(domain: string = 'https://edu.usamif.com') {
  return {
    "@context": "https://schema.org",
    "@type": "Organization",
    "name": "E-USAM",
    "url": domain,
    "logo": `${domain}/logo.png`,
    "description": "E-USAM - Online Learning Platform for Professional Development",
    "sameAs": [
      "https://twitter.com/eusam",
      "https://linkedin.com/company/eusam",
    ],
  };
}

// Website structured data
export function generateWebsiteJsonLD(domain: string = 'https://edu.usamif.com') {
  return {
    "@context": "https://schema.org",
    "@type": "WebSite",
    "name": "E-USAM",
    "url": domain,
    "potentialAction": {
      "@type": "SearchAction",
      "target": {
        "@type": "EntryPoint",
        "urlTemplate": `${domain}/courses?search={search_term_string}`
      },
      "query-input": "required name search_term_string"
    }
  };
}

// BreadcrumbList structured data
export function generateBreadcrumbJsonLD(
  items: Array<{ name: string; url: string }>,
  domain: string = 'https://edu.usamif.com'
) {
  return {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    "itemListElement": items.map((item, index) => ({
      "@type": "ListItem",
      "position": index + 1,
      "name": item.name,
      "item": item.url.startsWith('http') ? item.url : `${domain}${item.url}`,
    })),
  };
}

export default JsonLD;