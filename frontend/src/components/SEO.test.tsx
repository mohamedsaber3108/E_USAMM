import { render, waitFor } from '@testing-library/react'
import { HelmetProvider } from 'react-helmet-async'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import SEO, { NOINDEX_PATHS, buildCourseJsonLd, isNoindexPath } from './SEO'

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

  it('does not match look-alike public paths', () => {
    expect(isNoindexPath('/learning-paths')).toBe(false)
    expect(isNoindexPath('/profiles')).toBe(false)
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
