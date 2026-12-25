import { act, renderHook } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

const mutation = {
  mutateAsync: vi.fn().mockResolvedValue({}),
  mutate: vi.fn(),
  isPending: false,
  error: null,
}

vi.mock('@/entities/workProgram/hooks', () => ({
  useUpdateWorkProgramMutation: () => mutation,
}))

vi.mock('@/api/token', () => ({
  tokenStorage: { get: () => 'token-1', set: vi.fn(), clear: vi.fn() },
}))

import { useWorkProgramAutosave } from './use-work-program-autosave'
import { notifySaved, resetSaveStatus, useSaveStatus } from '@/shared/ui/save-status'

describe('useWorkProgramAutosave', () => {
  beforeEach(() => {
    mutation.mutateAsync.mockClear()
    mutation.mutate.mockClear()
    resetSaveStatus()
  })

  it('отправляет накопленные изменения при выгрузке страницы через fetch keepalive', () => {
    const fetchMock = vi.fn().mockResolvedValue(undefined)
    vi.stubGlobal('fetch', fetchMock)

    const { result } = renderHook(() => useWorkProgramAutosave('wp-1'))

    act(() => {
      result.current.save({
        responsible: [{ label: 'Председатель ЦМК', full_name: 'Сидоров Сидор' }],
      })
    })

    act(() => {
      window.dispatchEvent(new Event('pagehide'))
    })

    expect(fetchMock).toHaveBeenCalledTimes(1)
    const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit]
    expect(url).toBe('/api/v1/work-programs/wp-1')
    expect(init.method).toBe('PATCH')
    expect(init.keepalive).toBe(true)
    expect(init.headers).toMatchObject({
      Authorization: 'Bearer token-1',
      'Content-Type': 'application/json',
    })
    expect(JSON.parse(init.body as string)).toEqual({
      responsible: [{ label: 'Председатель ЦМК', full_name: 'Сидоров Сидор' }],
    })
  })

  it('не отправляет ничего, если накопленных изменений нет', () => {
    const fetchMock = vi.fn().mockResolvedValue(undefined)
    vi.stubGlobal('fetch', fetchMock)

    renderHook(() => useWorkProgramAutosave('wp-1'))

    act(() => {
      window.dispatchEvent(new Event('pagehide'))
    })

    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('публикует статус сохранения в глобальный индикатор', async () => {
    vi.useFakeTimers()
    let resolveSave: ((value: unknown) => void) | null = null
    mutation.mutateAsync.mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          resolveSave = resolve
        }),
    )

    const statusHook = renderHook(() => useSaveStatus())
    const { result } = renderHook(() => useWorkProgramAutosave('wp-1'))

    act(() => {
      result.current.save({
        responsible: [{ label: 'Председатель ЦМК', full_name: 'Иванов Иван' }],
      })
    })

    let flushPromise: Promise<void> | null = null
    act(() => {
      flushPromise = result.current.flush()
    })
    expect(statusHook.result.current).toBe('saving')

    await act(async () => {
      resolveSave?.({})
      await flushPromise
    })

    expect(statusHook.result.current).toBe('saved')

    act(() => {
      vi.advanceTimersByTime(2000)
    })
    expect(statusHook.result.current).toBe('idle')

    vi.useRealTimers()
  })

  it('публикует статус ошибки, если сохранение не удалось', async () => {
    vi.useFakeTimers()
    let rejectSave: ((error: unknown) => void) | null = null
    mutation.mutateAsync.mockImplementationOnce(
      () =>
        new Promise((_resolve, reject) => {
          rejectSave = reject
        }),
    )

    const statusHook = renderHook(() => useSaveStatus())
    const { result } = renderHook(() => useWorkProgramAutosave('wp-1'))

    act(() => {
      result.current.save({
        responsible: [{ label: 'Председатель ЦМК', full_name: 'Иванов Иван' }],
      })
    })

    let flushPromise: Promise<void> | null = null
    act(() => {
      flushPromise = result.current.flush().catch(() => undefined)
    })
    expect(statusHook.result.current).toBe('saving')

    await act(async () => {
      rejectSave?.(new Error('network'))
      await flushPromise
    })

    expect(statusHook.result.current).toBe('error')

    act(() => {
      notifySaved()
      vi.advanceTimersByTime(2000)
    })
    expect(statusHook.result.current).toBe('idle')

    vi.useRealTimers()
  })
})
