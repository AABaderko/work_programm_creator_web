import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { renderHook } from '@testing-library/react'
import type { ReactNode } from 'react'
import { describe, expect, it, vi } from 'vitest'
import { tokenStorage } from '@/api/token'

vi.mock('@/entities/session/api', () => ({
  sessionApi: {
    login: vi.fn().mockResolvedValue({ access_token: 'test-token', token_type: 'bearer' }),
    me: vi.fn(),
    logout: vi.fn(),
  },
}))

import { useLoginMutation } from '@/entities/session/hooks'

const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })

function wrapper({ children }: { children: ReactNode }): JSX.Element {
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
}

describe('useLoginMutation', () => {
  it('stores the access token after a successful login', async () => {
    const { result } = renderHook(() => useLoginMutation(), { wrapper })

    await result.current.mutateAsync({ login: 'admin', password: 'admin12345' })

    expect(tokenStorage.get()).toBe('test-token')
  })
})
