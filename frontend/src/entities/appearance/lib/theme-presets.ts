import type { ThemeName } from '../types'

/** CSS-переменные темы: имя переменной → HSL-триплет «тон насыщенность% светлота%». */
export interface ThemeVars {
  [cssVar: string]: string
}

export interface ThemePreset {
  name: ThemeName
  label: string
  /** Переменные светлой темы. */
  vars: ThemeVars
  /** Переменные тёмной темы: перекрывают светлые, когда включён класс .dark. */
  darkVars: ThemeVars
}

const DEFAULT_PRESET: ThemePreset = {
  name: 'default',
  label: 'Стандартная',
  vars: {},
  darkVars: {},
}

export const THEME_PRESETS: ThemePreset[] = [
  DEFAULT_PRESET,
  {
    name: 'blue',
    label: 'Синяя',
    vars: {
      '--primary': '224 76% 33%',
      '--primary-foreground': '210 40% 98%',
      '--ring': '224 76% 33%',
      '--accent': '214 60% 90%',
      '--accent-foreground': '224 76% 25%',
    },
    darkVars: {
      // Тёмная подложка акцента, чтобы текст не сливался со светлым фоном.
      '--accent': '224 40% 22%',
      '--accent-foreground': '214 60% 90%',
    },
  },
  {
    name: 'teal',
    label: 'Бирюзовая',
    vars: {
      '--primary': '172 66% 28%',
      '--primary-foreground': '180 40% 98%',
      '--ring': '172 66% 28%',
      '--accent': '168 50% 88%',
      '--accent-foreground': '172 70% 22%',
    },
    darkVars: {
      '--accent': '172 40% 18%',
      '--accent-foreground': '168 50% 88%',
    },
  },
  {
    name: 'violet',
    label: 'Фиолетовая',
    vars: {
      '--primary': '262 60% 45%',
      '--primary-foreground': '210 40% 98%',
      '--ring': '262 60% 45%',
      '--accent': '258 45% 90%',
      '--accent-foreground': '262 60% 30%',
    },
    darkVars: {
      '--accent': '262 40% 25%',
      '--accent-foreground': '258 45% 90%',
    },
  },
  {
    name: 'amber',
    label: 'Янтарная',
    vars: {
      '--primary': '36 85% 40%',
      '--primary-foreground': '32 40% 10%',
      '--ring': '36 85% 40%',
      '--accent': '43 80% 88%',
      '--accent-foreground': '30 60% 25%',
    },
    darkVars: {
      '--accent': '36 40% 20%',
      '--accent-foreground': '43 80% 88%',
    },
  },
  {
    name: 'rose',
    label: 'Розовая',
    vars: {
      '--primary': '347 65% 42%',
      '--primary-foreground': '210 40% 98%',
      '--ring': '347 65% 42%',
      '--accent': '350 55% 90%',
      '--accent-foreground': '347 65% 30%',
    },
    darkVars: {
      '--accent': '347 40% 22%',
      '--accent-foreground': '350 55% 88%',
    },
  },
]

/** Возвращает пресет по имени; неизвестное значение трактуется как стандартная палитра. */
export function getThemePreset(name: ThemeName): ThemePreset {
  return THEME_PRESETS.find((preset) => preset.name === name) ?? DEFAULT_PRESET
}

/** Применяет палитру к корню документа; переменные предыдущей темы сбрасываются.
 *  В тёмной теме поверх светлых переменных накладываются darkVars пресета. */
export function applyTheme(name: ThemeName, dark = false): void {
  const root = document.documentElement
  for (const preset of THEME_PRESETS) {
    for (const cssVar of Object.keys(preset.vars)) {
      root.style.removeProperty(cssVar)
    }
    for (const cssVar of Object.keys(preset.darkVars)) {
      root.style.removeProperty(cssVar)
    }
  }
  const preset = getThemePreset(name)
  for (const [cssVar, value] of Object.entries(preset.vars)) {
    root.style.setProperty(cssVar, value)
  }
  if (dark) {
    for (const [cssVar, value] of Object.entries(preset.darkVars)) {
      root.style.setProperty(cssVar, value)
    }
  }
}
