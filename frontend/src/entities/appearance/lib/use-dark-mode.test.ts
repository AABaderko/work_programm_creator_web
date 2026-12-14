import { renderHook } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

const { userAppearance } = vi.hoisted(() => ({
  userAppearance: { data: undefined as { mode?: string } | undefined },
}))

vi.mock('@/entities/appearance/hooks', () => ({
  useUserAppearanceQuery: () => userAppearance,
}))

import { useDarkMode } from '@/entities/appearance/lib/use-dark-mode'

describe('useDarkMode', () => {
  it('«dark» включает тёмную тему независимо от системы', () => {
    userAppearance.data = { mode: 'dark' }
    const { result } = renderHook(() => useDarkMode())
    expect(result.current).toBe(true)
  })

  it('«light» включает светлую тему независимо от системы', () => {
    userAppearance.data = { mode: 'light' }
    const { result } = renderHook(() => useDarkMode())
    expect(result.current).toBe(false)
  })

  it('без настроек пользователя используется системный режим (в jsdom — светлый)', () => {
    userAppearance.data = undefined
    const { result } = renderHook(() => useDarkMode())
    expect(result.current).toBe(false)
  })
})
