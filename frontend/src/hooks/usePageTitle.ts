import { useEffect } from 'react'
import { useLocation } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { pageTitleKey, pageTitlesEnabled } from '@/lib/pageTitles'

/**
 * WT-10: sets document.title for listed routes. Does nothing when the build variable is off
 * or the route is not listed (those pages keep their own <SEO> title).
 */
export function usePageTitle(): void {
  const { pathname } = useLocation()
  const { t, i18n } = useTranslation()
  const on = pageTitlesEnabled()
  const key = on ? pageTitleKey(pathname) : null
  const language = i18n.language
  useEffect(() => {
    if (!key) return
    document.title = `${t(key)} | E-USAM`
  }, [key, language, t])
}
