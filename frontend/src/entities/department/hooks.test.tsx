import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { renderHook, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import { describe, expect, it, vi } from 'vitest'

vi.mock('@/entities/department/api', () => ({
  departmentApi: {
    list: vi
      .fn()
      .mockResolvedValue([{ id: 'dep-1', code: 'АИТ', name: 'АИТ', head: null, is_system: true }]),
  },
}))

import { useDepartmentsQuery } from '@/entities/department/hooks'

const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })

function wrapper({ children }: { children: ReactNode }): JSX.Element {
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
}

describe('useDepartmentsQuery', () => {
  it('returns departments list', async () => {
    const { result } = renderHook(() => useDepartmentsQuery(), { wrapper })

    await waitFor(() => expect(result.current.isSuccess).toBe(true))

    expect(result.current.data).toHaveLength(1)
    expect(result.current.data?.[0]?.code).toBe('АИТ')
  })
})
