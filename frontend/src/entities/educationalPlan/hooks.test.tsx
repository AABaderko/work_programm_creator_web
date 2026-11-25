import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { renderHook, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import { describe, expect, it, vi } from 'vitest'

const { listMock, createMock } = vi.hoisted(() => ({
  listMock: vi.fn(),
  createMock: vi.fn(),
}))

vi.mock('@/entities/educationalPlan/api', () => ({
  educationalPlanApi: {
    list: listMock,
    create: createMock,
  },
}))

import {
  useCreateEducationalPlanMutation,
  useEducationalPlansQuery,
} from '@/entities/educationalPlan/hooks'

function createWrapper(queryClient: QueryClient) {
  return function Wrapper({ children }: { children: ReactNode }): JSX.Element {
    return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  }
}

describe('educationalPlan hooks', () => {
  it('returns a paginated list of educational plans', async () => {
    listMock.mockResolvedValueOnce({
      items: [
        {
          id: 'plan-1',
          file_name: 'plan.osf',
          group_name: 'Т-101',
          spec_code: '09.02.07',
          spec_name: 'Информационные системы',
          fgos_version: '4',
          document_type: 'спо',
          ed_form: 'очная',
          year_begin: 2024,
          fgos_number: null,
          fgos_date: null,
          ratif_number: null,
          ratif_date: null,
          uploaded_at: '2024-09-01T10:00:00Z',
          changed_at: null,
          is_active: true,
        },
      ],
      total: 1,
    })
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    const { result } = renderHook(() => useEducationalPlansQuery({ limit: 20 }), {
      wrapper: createWrapper(queryClient),
    })

    await waitFor(() => expect(result.current.isSuccess).toBe(true))

    expect(result.current.data?.total).toBe(1)
    expect(result.current.data?.items[0]?.spec_code).toBe('09.02.07')
    expect(listMock).toHaveBeenCalledWith({ limit: 20 })
  })

  it('passes the archive flag to the list API', async () => {
    listMock.mockResolvedValueOnce({ items: [], total: 0 })
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    const { result } = renderHook(() => useEducationalPlansQuery({ include_archived: true }), {
      wrapper: createWrapper(queryClient),
    })
    await waitFor(() => expect(result.current.isSuccess).toBe(true))
    expect(listMock).toHaveBeenCalledWith({ include_archived: true })
  })

  it('invalidates the list after creating a plan', async () => {
    createMock.mockResolvedValueOnce({ id: 'plan-2' })
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
    const { result } = renderHook(() => useCreateEducationalPlanMutation(), {
      wrapper: createWrapper(queryClient),
    })

    await result.current.mutateAsync({
      file_name: 'new.osf',
      spec_code: '09.02.07',
      spec_name: 'Информационные системы',
      fgos_version: '4',
      document_type: 'спо',
      ed_form: 'очная',
      year_begin: 2024,
    })

    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['educational-plans'] })
  })
})
