import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { renderHook, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@/entities/publication/api', () => ({
  publicationApi: {
    list: vi.fn().mockResolvedValue({
      items: [
        {
          id: 'pub-1',
          kind: 'book',
          language: 'ru',
          title: 'Русский язык',
          authors: 'Иванов И. И.',
          title_info: '',
          responsibility: '',
          edition_info: '',
          place: 'Москва',
          publisher: 'Наука',
          year: 2020,
          pages: '400',
          physical_info: '',
          series: '',
          series_issn: '',
          notes: '',
          isbn: '',
          container_title: '',
          issue: '',
          url: '',
                created_by_id: 'user-1',
          created_at: '2026-12-01T10:00:00Z',
          updated_at: '2026-12-01T10:00:00Z',
          reference: 'Иванов И. И. Русский язык. — Москва : Наука, 2020. — 400 с.',
        },
      ],
      total: 1,
    }),
    create: vi.fn().mockResolvedValue({ id: 'pub-2' }),
    update: vi.fn().mockResolvedValue({ id: 'pub-1' }),
    remove: vi.fn().mockResolvedValue(undefined),
  },
}))

import {
  useCreatePublicationMutation,
  useDeletePublicationMutation,
  usePublicationsQuery,
  useUpdatePublicationMutation,
} from '@/entities/publication/hooks'

const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })

function wrapper({ children }: { children: ReactNode }): JSX.Element {
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
}

describe('publication hooks', () => {
  beforeEach(() => {
    queryClient.clear()
  })

  it('returns publications list with reference', async () => {
    const { result } = renderHook(() => usePublicationsQuery(), { wrapper })

    await waitFor(() => expect(result.current.isSuccess).toBe(true))

    expect(result.current.data?.total).toBe(1)
    expect(result.current.data?.items[0]?.reference).toContain('Русский язык')
  })

  it('creates, updates and deletes publications', async () => {
    const { result: createResult } = renderHook(() => useCreatePublicationMutation(), {
      wrapper,
    })
    await createResult.current.mutateAsync({
      kind: 'book',
      language: 'ru',
      title: 'Новый источник',
    } as never)
    await waitFor(() => expect(createResult.current.isSuccess).toBe(true))

    const { result: updateResult } = renderHook(() => useUpdatePublicationMutation('pub-1'), {
      wrapper,
    })
    await updateResult.current.mutateAsync({
      kind: 'book',
      language: 'ru',
      title: 'Обновлённый источник',
    } as never)
    await waitFor(() => expect(updateResult.current.isSuccess).toBe(true))

    const { result: deleteResult } = renderHook(() => useDeletePublicationMutation(), {
      wrapper,
    })
    await deleteResult.current.mutateAsync('pub-1')
    await waitFor(() => expect(deleteResult.current.isSuccess).toBe(true))
  })
})
