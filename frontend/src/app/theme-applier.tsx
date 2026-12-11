import { useEffect } from 'react'
import { useAppearanceFaviconQuery, useAppearanceQuery } from '@/entities/appearance/hooks'
import { useLogoObjectUrl } from '@/entities/appearance/lib/use-logo-object-url'
import { applyTheme } from '@/entities/appearance/lib/theme-presets'

const DEFAULT_FAVICON = '/favicon.svg'

/** Применяет настройки сайта: палитру, favicon вкладки и название сайта в заголовке. */
export function ThemeApplier(): null {
  const appearanceQuery = useAppearanceQuery()
  const theme = appearanceQuery.data?.theme
  const siteName = appearanceQuery.data?.site_name
  const hasFavicon = Boolean(appearanceQuery.data?.favicon_file_id)
  const faviconQuery = useAppearanceFaviconQuery(hasFavicon)
  const faviconUrl = useLogoObjectUrl(faviconQuery.data)

  useEffect(() => {
    applyTheme(theme ?? 'default')
  }, [theme])

  useEffect(() => {
    const href = faviconUrl ?? DEFAULT_FAVICON
    let link = document.querySelector<HTMLLinkElement>("link[rel~='icon']")
    if (!link) {
      link = document.createElement('link')
      link.rel = 'icon'
      document.head.append(link)
    }
    if (link.dataset.custom === 'true' && !faviconUrl) {
      return
    }
    link.href = href
    link.dataset.custom = faviconUrl ? 'true' : 'false'
  }, [faviconUrl])

  useEffect(() => {
    if (siteName) document.title = siteName
  }, [siteName])

  return null
}
