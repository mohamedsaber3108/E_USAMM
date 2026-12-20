import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { render, act, waitFor } from '@testing-library/react'
import { MemoryRouter, Routes, Route, useNavigate } from 'react-router-dom'
import { HelmetProvider } from 'react-helmet-async'
import SEO from '@/components/SEO'
import i18n from '@/i18n'
import { usePageTitle } from './usePageTitle'

function Probe() {
  usePageTitle()
  return null
}

function mount(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Probe />
    </MemoryRouter>,
  )
}

describe('usePageTitle (WT-10)', () => {
  beforeEach(async () => {
    document.title = 'start'
    await i18n.changeLanguage('en')
  })
  afterEach(() => {
    vi.unstubAllEnvs()
  })

  it('flag on: sets the English title, then the Arabic title on language change', async () => {
    vi.stubEnv('VITE_WT_PAGE_TITLES', 'true')
    mount('/pricing')
    expect(document.title).toBe('Pricing | E-USAM')
    await act(async () => {
      await i18n.changeLanguage('ar')
    })
    expect(document.title).toBe('الأسعار | E-USAM')
  })

  it('flag on: a route with its own SEO title is left alone', () => {
    vi.stubEnv('VITE_WT_PAGE_TITLES', 'true')
    mount('/courses')
    expect(document.title).toBe('start')
  })

  it('flag on: SEO page -> mapped page -> back keeps each page title', async () => {
    vi.stubEnv('VITE_WT_PAGE_TITLES', 'true')
    let go: (to: string | number) => void = () => {}
    function Nav() {
      go = useNavigate() as typeof go
      return null
    }
    render(
      <HelmetProvider>
        <MemoryRouter initialEntries={['/courses']}>
          <Nav />
          <Probe />
          <Routes>
            <Route path="/courses" element={<SEO title="Browse Courses" />} />
            <Route path="/pricing" element={null} />
          </Routes>
        </MemoryRouter>
      </HelmetProvider>,
    )
    await waitFor(() => expect(document.title).toBe('Browse Courses | E-USAM'))
    act(() => go('/pricing'))
    await waitFor(() => expect(document.title).toBe('Pricing | E-USAM'))
    act(() => go(-1))
    await waitFor(() => expect(document.title).toBe('Browse Courses | E-USAM'))
  })

  it('flag unset: nothing changes', () => {
    mount('/pricing')
    expect(document.title).toBe('start')
  })
})
