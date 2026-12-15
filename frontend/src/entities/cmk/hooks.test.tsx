import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { renderHook, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import { describe, expect, it, vi } from 'vitest'

vi.mock('@/entities/cmk/api', () => ({
  cmkApi: {
    list: vi.fn().mockResolvedValue([
      {
        id: 'cmk-1',
        code: 'АИТ',
        name: 'АИТ',
        chair: { id: 'user-1', login: 'admin', short_name: 'Администратор' },
        department: null,
        is_system: true,
      },
    ]),
  },
}))

import { useCmksQuery } from '@/entities/cmk/hooks'

const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })

function wrapper({ children }: { children: ReactNode }): JSX.Element {
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
}

describe('useCmksQuery', () => {
  it('returns cmks list', async () => {
    const { result } = renderHook(() => useCmksQuery(), { wrapper })

    await waitFor(() => expect(result.current.isSuccess).toBe(true))

    expect(result.current.data).toHaveLength(1)
    expect(result.current.data?.[0]?.code).toBe('АИТ')
  })
})
