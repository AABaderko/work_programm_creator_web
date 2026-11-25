import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { renderHook, waitFor } from '@testing-library/react'
import type { ReactNode } from 'react'
import { describe, expect, it, vi } from 'vitest'

const { listMock, assignMock } = vi.hoisted(() => ({
  listMock: vi.fn(),
  assignMock: vi.fn(),
}))

vi.mock('@/entities/specialtyDepartment/api', () => ({
  specialtyDepartmentApi: { list: listMock, assign: assignMock },
}))

import {
  useAssignSpecialtyDepartmentMutation,
  useSpecialtyDepartmentsQuery,
} from '@/entities/specialtyDepartment/hooks'

function createWrapper(queryClient: QueryClient) {
  return function Wrapper({ children }: { children: ReactNode }): JSX.Element {
    return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  }
}

describe('specialtyDepartment hooks', () => {
  it('loads the list of codes', async () => {
    listMock.mockResolvedValueOnce({
      items: [{ id: 'spec-1', spec_code: '09.02.06', department_id: null }],
      total: 1,
    })
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    const { result } = renderHook(() => useSpecialtyDepartmentsQuery(), {
      wrapper: createWrapper(queryClient),
    })
    await waitFor(() => expect(result.current.isSuccess).toBe(true))
    expect(listMock).toHaveBeenCalledTimes(1)
    expect(result.current.data?.items[0]?.spec_code).toBe('09.02.06')
  })

  it('invalidates the list after assigning a department', async () => {
    assignMock.mockResolvedValueOnce({
      id: 'spec-1',
      spec_code: '09.02.06',
      department_id: 'dep-1',
    })
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
    const invalidate = vi.spyOn(queryClient, 'invalidateQueries')
    const { result } = renderHook(() => useAssignSpecialtyDepartmentMutation(), {
      wrapper: createWrapper(queryClient),
    })
    await result.current.mutateAsync({ id: 'spec-1', payload: { department_id: 'dep-1' } })
    expect(assignMock).toHaveBeenCalledWith('spec-1', { department_id: 'dep-1' })
    expect(invalidate).toHaveBeenCalledWith({ queryKey: ['specialty-departments'] })
  })
})
