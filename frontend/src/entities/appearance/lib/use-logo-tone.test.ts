import { renderHook, waitFor } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import type { LogoTone } from '@/entities/appearance/lib/logo-luminance'

const { computeImageToneMock } = vi.hoisted(() => ({ computeImageToneMock: vi.fn() }))

vi.mock('@/entities/appearance/lib/logo-luminance', () => ({
  computeImageTone: (...args: unknown[]) => computeImageToneMock(...args),
}))

import { useLogoTone } from '@/entities/appearance/lib/use-logo-tone'

describe('useLogoTone', () => {
  it('возвращает undefined, пока логотип не загружен, затем тон', async () => {
    computeImageToneMock.mockReset()
    computeImageToneMock.mockResolvedValueOnce('dark' as LogoTone)

    const { result, rerender } = renderHook(({ url }: { url?: string }) => useLogoTone(url), {
      initialProps: { url: undefined as string | undefined },
    })
    expect(result.current).toBeUndefined()

    rerender({ url: 'blob:logo' })
    await waitFor(() => {
      expect(result.current).toBe('dark')
    })
    expect(computeImageToneMock).toHaveBeenCalledWith('blob:logo')
  })

  it('при смене URL сбрасывает тон и считает заново', async () => {
    computeImageToneMock.mockReset()
    computeImageToneMock.mockResolvedValueOnce('dark' as LogoTone)
    computeImageToneMock.mockResolvedValueOnce('light' as LogoTone)

    const { result, rerender } = renderHook(({ url }: { url?: string }) => useLogoTone(url), {
      initialProps: { url: 'blob:old' as string | undefined },
    })
    await waitFor(() => {
      expect(result.current).toBe('dark')
    })

    rerender({ url: 'blob:new' })
    await waitFor(() => {
      expect(result.current).toBe('light')
    })
    expect(computeImageToneMock).toHaveBeenCalledTimes(2)
  })

  it('без URL тон не вычисляется', () => {
    computeImageToneMock.mockReset()
    const { result } = renderHook(({ url }: { url?: string }) => useLogoTone(url), {
      initialProps: { url: undefined as string | undefined },
    })
    expect(result.current).toBeUndefined()
    expect(computeImageToneMock).not.toHaveBeenCalled()
  })
})
