import { useEffect } from 'react'
import {
  useAppearanceFaviconQuery,
  useAppearanceQuery,
  useUserAppearanceQuery,
} from '@/entities/appearance/hooks'
import { useLogoObjectUrl } from '@/entities/appearance/lib/use-logo-object-url'
import { applyTheme } from '@/entities/appearance/lib/theme-presets'
import { applyDarkMode } from '@/entities/appearance/lib/theme-mode'
import { useDarkMode } from '@/entities/appearance/lib/use-dark-mode'

const DEFAULT_FAVICON = '/favicon.svg'

/** Применяет настройки внешнего вида: палитру, тёмную/светлую тему, favicon и название сайта. */
export function ThemeApplier(): null {
  const appearanceQuery = useAppearanceQuery()
  const userAppearanceQuery = useUserAppearanceQuery()
  // Личная тема пользователя приоритетнее темы сайта по умолчанию.
  const theme = userAppearanceQuery.data?.theme ?? appearanceQuery.data?.theme
  const siteName = appearanceQuery.data?.site_name
  const hasFavicon = Boolean(appearanceQuery.data?.favicon_file_id)
  const faviconQuery = useAppearanceFaviconQuery(hasFavicon)
  const faviconUrl = useLogoObjectUrl(faviconQuery.data)
  const dark = useDarkMode()

  useEffect(() => {
    // Палитра и тёмная тема применяются вместе: тёмные пресеты перекрывают светлые.
    applyTheme(theme ?? 'default', dark)
    applyDarkMode(dark)
  }, [theme, dark])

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
