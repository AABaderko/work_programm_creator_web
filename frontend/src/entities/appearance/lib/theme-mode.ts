import type { ThemeMode } from '../types'

/** Есть ли в системе/браузере предпочтение тёмной темы (prefers-color-scheme). */
export function prefersDarkScheme(): boolean {
  return (
    typeof window !== 'undefined' &&
    typeof window.matchMedia === 'function' &&
    window.matchMedia('(prefers-color-scheme: dark)').matches
  )
}

/** Разрешает тёмный режим: personal выбор «light»/«dark» приоритетнее системного. */
export function resolveDarkMode(mode: ThemeMode, systemDark: boolean): boolean {
  if (mode === 'dark') return true
  if (mode === 'light') return false
  return systemDark
}

/** Применяет или снимает тёмную тему у корня документа (Tailwind: darkMode: class). */
export function applyDarkMode(dark: boolean): void {
  const root = document.documentElement
  root.classList.toggle('dark', dark)
  root.style.colorScheme = dark ? 'dark' : 'light'
}

/** Подписка на смену системной темы; возвращает функцию отписки. */
export function watchSystemDark(listener: (dark: boolean) => void): () => void {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
    return () => undefined
  }
  const media = window.matchMedia('(prefers-color-scheme: dark)')
  const handler = (event: MediaQueryListEvent): void => listener(event.matches)
  media.addEventListener('change', handler)
  return () => media.removeEventListener('change', handler)
}
