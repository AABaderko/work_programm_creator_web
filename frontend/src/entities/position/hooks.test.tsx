import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { renderHook, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import { describe, expect, it, vi } from 'vitest'

vi.mock('@/entities/position/api', () => ({
  positionApi: {
    list: vi
      .fn()
      .mockResolvedValue([
        { id: 'pos-1', code: 'teacher', name: 'Преподаватель', is_system: true },
      ]),
  },
}))

import { usePositionsQuery } from '@/entities/position/hooks'

const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })

function wrapper({ children }: { children: ReactNode }): JSX.Element {
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
}

describe('usePositionsQuery', () => {
  it('returns positions list', async () => {
    const { result } = renderHook(() => usePositionsQuery(), { wrapper })

    await waitFor(() => expect(result.current.isSuccess).toBe(true))

    expect(result.current.data).toHaveLength(1)
    expect(result.current.data?.[0]?.code).toBe('teacher')
  })
})
