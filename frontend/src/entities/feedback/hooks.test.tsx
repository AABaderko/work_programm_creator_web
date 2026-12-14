import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { renderHook, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import { describe, expect, it, vi } from 'vitest'
import { tokenStorage } from '@/api/token'

const { createMock, unreadMock } = vi.hoisted(() => ({
  createMock: vi.fn(),
  unreadMock: vi.fn(),
}))

vi.mock('@/entities/feedback/api', () => ({
  feedbackApi: {
    create: createMock,
    listMine: vi.fn().mockResolvedValue({ items: [], total: 0 }),
    unreadCount: unreadMock,
  },
}))

import { useCreateFeedbackMutation, useFeedbackUnreadQuery } from '@/entities/feedback/hooks'

function createWrapper(): ({ children }: { children: ReactNode }) => JSX.Element {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false }, mutations: { retry: false } },
  })
  return function Wrapper({ children }: { children: ReactNode }): JSX.Element {
    return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  }
}

describe('feedback hooks', () => {
  it('возвращает количество непрочитанных ответов', async () => {
    unreadMock.mockResolvedValueOnce({ count: 2 })
    tokenStorage.set('test-token')

    const { result } = renderHook(() => useFeedbackUnreadQuery(), { wrapper: createWrapper() })

    await waitFor(() => expect(result.current.data?.count).toBe(2))
    expect(unreadMock).toHaveBeenCalledTimes(1)
  })

  it('отправляет обращение через мутацию', async () => {
    createMock.mockResolvedValueOnce({ id: 'feedback-1' })

    const { result } = renderHook(() => useCreateFeedbackMutation(), {
      wrapper: createWrapper(),
    })

    await result.current.mutateAsync({
      type: 'error',
      page_url: '/plans/1',
      page_title: 'Учебный план',
      message: 'При сохранении появляется ошибка',
      error_details: 'TypeError: boom',
    })

    expect(createMock).toHaveBeenCalledWith(
      expect.objectContaining({ type: 'error', page_url: '/plans/1' }),
    )
  })
})
