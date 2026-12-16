import { render, waitFor } from '@testing-library/react'
import { HelmetProvider } from 'react-helmet-async'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import SEO, { NOINDEX_PATHS, buildCourseJsonLd, isNoindexPath, safeJsonLd } from './SEO'

function renderAt(path: string, props: { url?: string } = {}) {
  render(
    <HelmetProvider>
      <MemoryRouter initialEntries={[path]}>
        <SEO title="T" {...props} />
      </MemoryRouter>
    </HelmetProvider>,
  )
}

const head = (sel: string) => document.head.querySelector(sel)

describe('SEO canonical and og:url (WT-09)', () => {
  it('defaults to the current path', async () => {
    renderAt('/courses/python-basics?x=1')
    await waitFor(() =>
      expect(head('link[rel="canonical"]')?.getAttribute('href')).toBe('https://edu.usamif.com/courses/python-basics'),
    )
    expect(head('meta[property="og:url"]')?.getAttribute('content')).toBe('https://edu.usamif.com/courses/python-basics')
  })

  it('uses the root URL for /', async () => {
    renderAt('/')
    await waitFor(() => expect(head('link[rel="canonical"]')?.getAttribute('href')).toBe('https://edu.usamif.com'))
  })

  it('an explicit url prop still wins', async () => {
    renderAt('/anything', { url: '/pricing' })
    await waitFor(() => expect(head('link[rel="canonical"]')?.getAttribute('href')).toBe('https://edu.usamif.com/pricing'))
  })
})

describe('SEO noindex (WT-09)', () => {
  it('every NOINDEX_PATHS entry renders noindex, also nested', async () => {
    for (const p of NOINDEX_PATHS) {
      expect(isNoindexPath(p)).toBe(true)
      expect(isNoindexPath(`${p}/x`)).toBe(true)
    }
  })

  it('renders the noindex meta in the head', async () => {
    renderAt('/admin/users')
    await waitFor(() => expect(head('meta[name="robots"]')?.getAttribute('content')).toContain('noindex'))
  })

  it('never noindexes public pages', async () => {
    const pub = ['/', '/courses', '/courses/abc', '/programs', '/programs/abc', '/pricing', '/certificates/verify/xyz']
    for (const p of pub) {
      expect(isNoindexPath(p), p).toBe(false)
      expect(NOINDEX_PATHS.some((n) => p === n || p.startsWith(`${n}/`)), p).toBe(false)
    }
    renderAt('/courses/abc')
    await waitFor(() => expect(head('meta[name="robots"]')?.getAttribute('content')).toBe('index, follow'))
  })

  it('private lists /certificates and /badges are noindex, exact path only', () => {
    expect(isNoindexPath('/certificates')).toBe(true)
    expect(isNoindexPath('/badges')).toBe(true)
    expect(isNoindexPath('/certificates/verify/abc')).toBe(false)
  })

  it('the noindex prop forces noindex on any path (404 page)', async () => {
    render(
      <HelmetProvider>
        <MemoryRouter initialEntries={['/no-such-page']}>
          <SEO title="T" noindex />
        </MemoryRouter>
      </HelmetProvider>,
    )
    await waitFor(() => expect(head('meta[name="robots"]')?.getAttribute('content')).toBe('noindex, nofollow'))
  })

  it('does not match look-alike public paths', () => {
    expect(isNoindexPath('/learning-paths')).toBe(false)
    expect(isNoindexPath('/profiles')).toBe(false)
  })
})

describe('safeJsonLd escaping (WT-09)', () => {
  const hostile = '</script><script>alert(1)</script> & <b> \u2028\u2029'

  it('escapes < > & and U+2028/2029 and still round-trips', () => {
    const out = safeJsonLd(buildCourseJsonLd({ title: hostile, slug: 'c', description: hostile }))
    expect(out).not.toMatch(/[<>&\u2028\u2029]/)
    expect(out).not.toContain('</script>')
    expect(JSON.parse(out).name).toBe(hostile)
  })

  it('a hostile title cannot break out of the script tag in the head', async () => {
    render(
      <HelmetProvider>
        <MemoryRouter initialEntries={['/courses/x']}>
          <SEO title="T" jsonLd={buildCourseJsonLd({ title: hostile, slug: 'x' })} />
        </MemoryRouter>
      </HelmetProvider>,
    )
    await waitFor(() => expect(head('script[type="application/ld+json"]')).not.toBeNull())
    const el = head('script[type="application/ld+json"]') as HTMLScriptElement
    expect(el.textContent).not.toContain('</script>')
    expect(JSON.parse(el.textContent || '{}').name).toBe(hostile)
    expect(document.head.querySelectorAll('script:not([type])').length).toBe(0)
  })
})

describe('buildCourseJsonLd rating (WT-09)', () => {
  const base = { title: 'C', slug: 'c' }
  it('omits rating with 0 or missing reviews', () => {
    expect(buildCourseJsonLd({ ...base, average_rating: 4.5, enrollment_count: 90 })).not.toHaveProperty('aggregateRating')
    expect(buildCourseJsonLd({ ...base, average_rating: 4.5, review_count: 0 })).not.toHaveProperty('aggregateRating')
  })
  it('includes the real review count', () => {
    const ld = buildCourseJsonLd({ ...base, average_rating: 4.5, review_count: 12 }) as {
      aggregateRating: { ratingCount: number }
    }
    expect(ld.aggregateRating.ratingCount).toBe(12)
  })
})
