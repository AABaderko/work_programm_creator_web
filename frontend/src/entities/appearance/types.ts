/** Настройки внешнего вида сайта: палитра, название, логотип и favicon. */

export type ThemeName = 'default' | 'blue' | 'teal' | 'violet' | 'amber' | 'rose'

/** Режим темы: system — следовать тёмной/светлой теме системы или браузера. */
export type ThemeMode = 'system' | 'light' | 'dark'

export interface SiteAppearance {
  theme: ThemeName
  site_name: string
  logo_backdrop: boolean
  logo_file_id: string | null
  favicon_file_id: string | null
  updated_at: string
}

export interface UpdateAppearanceRequest {
  theme: ThemeName
  site_name: string
  logo_backdrop: boolean
}

/** Личные настройки внешнего вида: null — использовать тему сайта по умолчанию. */
export interface UserAppearance {
  theme: ThemeName | null
  mode: ThemeMode
  updated_at: string
}

export interface UpdateUserAppearanceRequest {
  theme: ThemeName | null
  mode: ThemeMode
}
