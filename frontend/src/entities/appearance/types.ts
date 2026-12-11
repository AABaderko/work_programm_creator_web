/** Настройки внешнего вида сайта: палитра, название, логотип и favicon. */

export type ThemeName = 'default' | 'blue' | 'teal' | 'violet' | 'amber' | 'rose'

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
