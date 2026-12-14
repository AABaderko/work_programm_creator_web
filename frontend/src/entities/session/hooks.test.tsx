import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { renderHook } from '@testing-library/react'
import type { ReactNode } from 'react'
import { describe, expect, it, vi } from 'vitest'
import { tokenStorage } from '@/api/token'
import { queryKeys } from '@/api/query-keys'

vi.mock('@/entities/session/api', () => ({
  sessionApi: {
    login: vi.fn().mockResolvedValue({ access_token: 'test-token', token_type: 'bearer' }),
    me: vi.fn(),
    logout: vi.fn().mockResolvedValue(undefined),
  },
}))

import { useLoginMutation, useLogoutMutation } from '@/entities/session/hooks'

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

  it('сбрасывает личные настройки темы прежнего пользователя', async () => {
    queryClient.setQueryData(queryKeys.userAppearance, { theme: 'blue', mode: 'dark' })
    queryClient.setQueryData(queryKeys.session, { id: '1' })
    const { result } = renderHook(() => useLoginMutation(), { wrapper })

    await result.current.mutateAsync({ login: 'other', password: 'secret' })

    expect(queryClient.getQueryState(queryKeys.userAppearance)?.isInvalidated).toBe(true)
    expect(queryClient.getQueryState(queryKeys.session)?.isInvalidated).toBe(true)
  })
})

describe('useLogoutMutation', () => {
  it('очищает токен и сбрасывает кеш с данными пользователя', async () => {
    queryClient.setQueryData(queryKeys.userAppearance, { theme: 'blue', mode: 'dark' })
    queryClient.setQueryData(queryKeys.session, { id: '1' })
    const { result } = renderHook(() => useLogoutMutation(), { wrapper })

    await result.current.mutateAsync(undefined)

    expect(tokenStorage.get()).toBeNull()
    expect(queryClient.getQueryData(queryKeys.userAppearance)).toBeUndefined()
    expect(queryClient.getQueryData(queryKeys.session)).toBeUndefined()
  })
})
