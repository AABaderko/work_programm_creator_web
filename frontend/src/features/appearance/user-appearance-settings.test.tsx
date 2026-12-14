import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import type { UserAppearance } from '@/entities/appearance/types'

const { mutateMock } = vi.hoisted(() => ({ mutateMock: vi.fn() }))

const appearance: UserAppearance = {
  theme: null,
  mode: 'system',
  updated_at: '2026-12-14T00:00:00Z',
}

vi.mock('@/entities/appearance/hooks', () => ({
  useUserAppearanceQuery: () => ({ data: appearance, isPending: false, isError: false }),
  useUpdateUserAppearanceMutation: () => ({ mutateAsync: mutateMock, isPending: false }),
}))

vi.mock('sonner', () => ({
  toast: { success: vi.fn(), error: vi.fn() },
}))

import { UserAppearanceSettings } from '@/features/appearance/user-appearance-settings'

describe('UserAppearanceSettings', () => {
  it('показывает личную палитру, вариант «как на сайте» и переключатель темы', () => {
    render(<UserAppearanceSettings />)
    expect(screen.getByText('Личная тема')).toBeInTheDocument()
    expect(screen.getByRole('radio', { name: /Как на сайте/ })).toHaveAttribute(
      'aria-checked',
      'true',
    )
    expect(screen.getByRole('radio', { name: /Синяя/ })).toBeInTheDocument()
    expect(screen.getByRole('radio', { name: /Системная/ })).toHaveAttribute('aria-checked', 'true')
    expect(screen.getByRole('radio', { name: /Светлая/ })).toBeInTheDocument()
    expect(screen.getByRole('radio', { name: /Тёмная/ })).toBeInTheDocument()
  })

  it('выбирает личную палитру с текущим режимом темы', async () => {
    mutateMock.mockReset()
    mutateMock.mockResolvedValueOnce({ ...appearance, theme: 'blue' })
    render(<UserAppearanceSettings />)
    fireEvent.click(screen.getByRole('radio', { name: /Синяя/ }))
    await waitFor(() => {
      expect(mutateMock).toHaveBeenCalledWith({ theme: 'blue', mode: 'system' })
    })
  })

  it('включает тёмную тему с текущей палитрой', async () => {
    mutateMock.mockReset()
    mutateMock.mockResolvedValueOnce({ ...appearance, mode: 'dark' })
    render(<UserAppearanceSettings />)
    fireEvent.click(screen.getByRole('radio', { name: /Тёмная/ }))
    await waitFor(() => {
      expect(mutateMock).toHaveBeenCalledWith({ theme: null, mode: 'dark' })
    })
  })

  it('включает светлую тему независимо от настроек системы', async () => {
    mutateMock.mockReset()
    mutateMock.mockResolvedValueOnce({ ...appearance, mode: 'light' })
    render(<UserAppearanceSettings />)
    fireEvent.click(screen.getByRole('radio', { name: /Светлая/ }))
    await waitFor(() => {
      expect(mutateMock).toHaveBeenCalledWith({ theme: null, mode: 'light' })
    })
  })
})
