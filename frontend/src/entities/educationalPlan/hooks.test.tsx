import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { renderHook, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import type { EducationalPlan, EducationalPlanListResponse } from '@/entities/educationalPlan/types'
import { describe, expect, it, vi } from 'vitest'

const { listMock, yearsMock, createMock, importMock, updateMock, removeMock } = vi.hoisted(() => ({
  listMock: vi.fn(),
  yearsMock: vi.fn(),
  createMock: vi.fn(),
  importMock: vi.fn(),
  updateMock: vi.fn(),
  removeMock: vi.fn(),
}))

vi.mock('@/entities/educationalPlan/api', () => ({
  educationalPlanApi: {
    list: listMock,
    years: yearsMock,
    create: createMock,
    import: importMock,
    update: updateMock,
    remove: removeMock,
  },
}))

import {
  useCreateEducationalPlanMutation,
  useDeleteEducationalPlanMutation,
  useEducationalPlanYearsQuery,
  useEducationalPlansQuery,
  useImportEducationalPlanMutation,
  useUpdateEducationalPlanMutation,
} from '@/entities/educationalPlan/hooks'

const plan: EducationalPlan = {
  id: 'plan-1',
  file_name: 'plan.osf',
  file_id: null,
  group_name: 'Т-101',
  spec_code: '09.02.07',
  spec_name: 'Информационные системы',
  fgos_version: '4',
  document_type: 'спо',
  program_kind: 'специальность',
  ed_form: 'очная',
  year_begin: 2024,
  mandatory_diff_credits: true,
  fgos_number: null,
  fgos_date: null,
  ratif_number: null,
  ratif_date: null,
  ratif_name: null,
  uploaded_at: '2024-09-01T10:00:00Z',
  changed_at: null,
}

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
          program_kind: 'специальность',
          ed_form: 'очная',
          year_begin: 2024,
          fgos_number: null,
          fgos_date: null,
          ratif_number: null,
          ratif_date: null,
          ratif_name: null,
          uploaded_at: '2024-09-01T10:00:00Z',
          changed_at: null,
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

  it('оставляет предыдущий список видимым, пока загружается новый поиск', async () => {
    listMock.mockReset()
    const firstPage: EducationalPlanListResponse = { items: [plan], total: 1 }
    listMock.mockResolvedValueOnce(firstPage)
    let resolveNext: ((value: EducationalPlanListResponse) => void) | undefined
    listMock.mockImplementationOnce(
      () =>
        new Promise<EducationalPlanListResponse>((resolve) => {
          resolveNext = resolve
        }),
    )
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    const { result, rerender } = renderHook(
      ({ search }: { search: string }) => useEducationalPlansQuery({ search, limit: 20 }),
      { initialProps: { search: '' }, wrapper: createWrapper(queryClient) },
    )
    await waitFor(() => expect(result.current.data?.total).toBe(1))
    rerender({ search: 'abc' })
    await waitFor(() => expect(result.current.isFetching).toBe(true))
    expect(result.current.data?.items[0]?.spec_code).toBe('09.02.07')
    expect(resolveNext).toBeDefined()
    resolveNext?.({ items: [], total: 0 })
    await waitFor(() => expect(result.current.data?.items).toHaveLength(0))
  })

  it('загружает года начала, которые есть в базе', async () => {
    yearsMock.mockResolvedValueOnce([2027, 2026])
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    const { result } = renderHook(() => useEducationalPlanYearsQuery(), {
      wrapper: createWrapper(queryClient),
    })
    await waitFor(() => expect(result.current.data).toEqual([2027, 2026]))
    expect(yearsMock).toHaveBeenCalledWith()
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
      program_kind: 'специальность',
      ed_form: 'очная',
      year_begin: 2024,
    })

    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['educational-plans'] })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['specialty-departments'] })
  })

  it('обновляет коды специальностей после импорта плана', async () => {
    importMock.mockResolvedValueOnce({ id: 'plan-imported' })
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
    const { result } = renderHook(() => useImportEducationalPlanMutation(), {
      wrapper: createWrapper(queryClient),
    })

    await result.current.mutateAsync({ file: new File(['x'], 'plan.osf') })

    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['specialty-departments'] })
  })

  it('обновляет коды специальностей после редактирования плана', async () => {
    updateMock.mockResolvedValueOnce({ id: 'plan-3' })
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
    const { result } = renderHook(() => useUpdateEducationalPlanMutation(), {
      wrapper: createWrapper(queryClient),
    })

    await result.current.mutateAsync({ id: 'plan-3', payload: { spec_code: '09.02.06' } })

    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['specialty-departments'] })
  })

  it('обновляет коды специальностей после удаления плана', async () => {
    removeMock.mockResolvedValueOnce(undefined)
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
    const { result } = renderHook(() => useDeleteEducationalPlanMutation(), {
      wrapper: createWrapper(queryClient),
    })

    await result.current.mutateAsync('plan-4')

    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['specialty-departments'] })
  })
})
