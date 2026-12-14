import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import type { LogoTone } from '@/entities/appearance/lib/logo-luminance'
import type { SiteAppearance } from '@/entities/appearance/types'

const { appearanceMutateMock, uploadMutateMock, toneState } = vi.hoisted(() => ({
  appearanceMutateMock: vi.fn(),
  uploadMutateMock: vi.fn(),
  toneState: { value: undefined as LogoTone | undefined },
}))

const appearance: SiteAppearance = {
  theme: 'default',
  site_name: 'Work Program Creator',
  logo_backdrop: true,
  logo_file_id: null,
  favicon_file_id: null,
  updated_at: '2026-12-10T00:00:00Z',
}

vi.mock('@/entities/appearance/hooks', () => ({
  useAppearanceQuery: () => ({ data: appearance, isPending: false, isError: false }),
  useAppearanceLogoQuery: () => ({ data: undefined, isPending: false }),
  useAppearanceFaviconQuery: () => ({ data: undefined, isPending: false }),
  useUpdateAppearanceMutation: () => ({ mutateAsync: appearanceMutateMock, isPending: false }),
  useUploadLogoMutation: () => ({ mutateAsync: uploadMutateMock, isPending: false }),
  useRemoveLogoMutation: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useUploadFaviconMutation: () => ({ mutateAsync: uploadMutateMock, isPending: false }),
  useRemoveFaviconMutation: () => ({ mutateAsync: vi.fn(), isPending: false }),
}))

vi.mock('@/entities/appearance/lib/use-logo-tone', () => ({
  useLogoTone: () => toneState.value,
}))

vi.mock('sonner', () => ({
  toast: { success: vi.fn(), error: vi.fn() },
}))

import { AppearanceSettings } from '@/features/appearance/appearance-settings'
import { previewBackgroundClass } from '@/features/appearance/appearance-settings'

describe('AppearanceSettings', () => {
  it('показывает палитры и выбирает новую с текущим названием сайта', async () => {
    appearanceMutateMock.mockReset()
    appearanceMutateMock.mockResolvedValueOnce(appearance)
    render(<AppearanceSettings canManage />)

    expect(screen.getByText('Стандартная')).toBeInTheDocument()
    expect(screen.getByText('Синяя')).toBeInTheDocument()
    expect(screen.getByRole('radio', { name: /Бирюзовая/ })).toBeInTheDocument()

    fireEvent.click(screen.getByRole('radio', { name: /Синяя/ }))

    await waitFor(() => {
      expect(appearanceMutateMock).toHaveBeenCalledWith({
        theme: 'blue',
        site_name: 'Work Program Creator',
        logo_backdrop: true,
      })
    })
  })

  it('сохраняет название сайта', async () => {
    appearanceMutateMock.mockReset()
    appearanceMutateMock.mockResolvedValueOnce(appearance)
    render(<AppearanceSettings canManage />)

    const input = screen.getByLabelText('Название сайта', { selector: '#site-name' })
    fireEvent.change(input, { target: { value: 'Рабочие программы' } })
    fireEvent.click(screen.getByRole('button', { name: 'Сохранить' }))

    await waitFor(() => {
      expect(appearanceMutateMock).toHaveBeenCalledWith({
        theme: 'default',
        site_name: 'Рабочие программы',
        logo_backdrop: true,
      })
    })
  })

  it('переключает подложку логотипа', async () => {
    appearanceMutateMock.mockReset()
    appearanceMutateMock.mockResolvedValueOnce(appearance)
    render(<AppearanceSettings canManage />)

    fireEvent.click(screen.getByRole('switch', { name: 'Подложка для логотипа' }))

    await waitFor(() => {
      expect(appearanceMutateMock).toHaveBeenCalledWith({
        theme: 'default',
        site_name: 'Work Program Creator',
        logo_backdrop: false,
      })
    })
  })

  it('не даёт менять настройки без прав', () => {
    appearanceMutateMock.mockReset()
    render(<AppearanceSettings canManage={false} />)

    expect(screen.getByRole('radio', { name: /Синяя/ })).toBeDisabled()
    expect(screen.queryByRole('button', { name: /Загрузить логотип/ })).toBeNull()
    expect(screen.queryByRole('button', { name: /Загрузить favicon/ })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Сохранить' })).toBeNull()
  })
})

describe('автоинверсия фона превью логотипа и favicon', () => {
  it('тёмное изображение — светлый фон, светлое — тёмный, без изображения — обычная подложка', () => {
    expect(previewBackgroundClass('dark')).toBe('bg-white')
    expect(previewBackgroundClass('light')).toBe('bg-zinc-900')
    expect(previewBackgroundClass('mixed')).toBe('bg-muted/30')
    expect(previewBackgroundClass(undefined)).toBe('bg-muted/30')
  })

  it('фон превью подстраивается под тон изображения', () => {
    toneState.value = 'dark'
    const { container, unmount } = render(<AppearanceSettings canManage />)
    const previews = container.querySelectorAll('.h-20.w-20')
    expect(previews.length).toBe(2)
    for (const preview of previews) {
      expect(preview.className).toContain('bg-white')
      expect(preview.className).not.toContain('bg-muted')
    }
    unmount()

    toneState.value = 'light'
    const light = render(<AppearanceSettings canManage />)
    for (const preview of light.container.querySelectorAll('.h-20.w-20')) {
      expect(preview.className).toContain('bg-zinc-900')
    }
    light.unmount()
  })
})
