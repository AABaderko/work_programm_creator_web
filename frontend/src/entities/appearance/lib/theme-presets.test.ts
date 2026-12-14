import { describe, expect, it } from 'vitest'
import { applyTheme, getThemePreset, THEME_PRESETS } from './theme-presets'

describe('getThemePreset', () => {
  it('возвращает пресет по имени', () => {
    expect(getThemePreset('blue').label).toBe('Синяя')
  })

  it('неизвестное значение трактуется как стандартная палитра', () => {
    expect(getThemePreset('rainbow' as never).name).toBe('default')
  })
})

describe('applyTheme', () => {
  it('устанавливает CSS-переменные выбранной палитры', () => {
    applyTheme('blue')
    expect(document.documentElement.style.getPropertyValue('--primary')).toBe('224 76% 33%')
  })

  it('стандартная палитра сбрасывает переменные предыдущей темы', () => {
    applyTheme('blue')
    applyTheme('default')
    expect(document.documentElement.style.getPropertyValue('--primary')).toBe('')
  })

  it('в светлой теме акцент тёмный текст на светлой подложке', () => {
    applyTheme('blue', false)
    expect(document.documentElement.style.getPropertyValue('--accent')).toBe('214 60% 90%')
    expect(document.documentElement.style.getPropertyValue('--accent-foreground')).toBe(
      '224 76% 25%',
    )
  })

  it('в тёмной теме акцент — тёмная подложка со светлым текстом', () => {
    applyTheme('blue', true)
    expect(document.documentElement.style.getPropertyValue('--accent')).toBe('224 40% 22%')
    expect(document.documentElement.style.getPropertyValue('--accent-foreground')).toBe(
      '214 60% 90%',
    )
    expect(document.documentElement.style.getPropertyValue('--primary')).toBe('224 76% 33%')
  })

  it('после тёмной темы светлая сбрасывает тёмные акцентные переменные', () => {
    applyTheme('blue', true)
    applyTheme('blue', false)
    expect(document.documentElement.style.getPropertyValue('--accent')).toBe('214 60% 90%')
  })
})

describe('THEME_PRESETS', () => {
  it('у каждого пресета есть цвет для предпросмотра', () => {
    for (const preset of THEME_PRESETS) {
      if (preset.name !== 'default') {
        expect(preset.vars['--primary'], preset.name).toBeTruthy()
      }
      expect(preset.label, preset.name).toBeTruthy()
    }
  })
})
