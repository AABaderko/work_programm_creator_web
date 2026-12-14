import { describe, expect, it } from 'vitest'
import { applyDarkMode, resolveDarkMode } from '@/entities/appearance/lib/theme-mode'

describe('resolveDarkMode', () => {
  it('«dark» включает тёмную тему независимо от системы', () => {
    expect(resolveDarkMode('dark', false)).toBe(true)
  })

  it('«light» включает светлую тему независимо от системы', () => {
    expect(resolveDarkMode('light', true)).toBe(false)
  })

  it('«system» следует системной теме', () => {
    expect(resolveDarkMode('system', true)).toBe(true)
    expect(resolveDarkMode('system', false)).toBe(false)
  })
})

describe('applyDarkMode', () => {
  it('переключает класс dark у корня документа', () => {
    applyDarkMode(true)
    expect(document.documentElement.classList.contains('dark')).toBe(true)
    expect(document.documentElement.style.colorScheme).toBe('dark')

    applyDarkMode(false)
    expect(document.documentElement.classList.contains('dark')).toBe(false)
    expect(document.documentElement.style.colorScheme).toBe('light')
  })
})
