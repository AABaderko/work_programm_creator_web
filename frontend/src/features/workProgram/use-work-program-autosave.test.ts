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

describe('useWorkProgramAutosave', () => {
  beforeEach(() => {
    mutation.mutateAsync.mockClear()
    mutation.mutate.mockClear()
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
})
