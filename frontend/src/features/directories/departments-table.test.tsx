import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import type { ReactNode } from 'react'
import { describe, expect, it } from 'vitest'
import type { Department } from '@/entities/department/types'
import { DepartmentsTable } from '@/features/directories/departments-table'

const department: Department = {
  id: 'dep-1',
  code: 'АИТ',
  name: 'Отделение информационных технологий',
  head: null,
  is_system: true,
}

function wrapper({ children }: { children: ReactNode }): JSX.Element {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
}

describe('DepartmentsTable', () => {
  it('скрывает колонку действий, когда нет доступных действий', () => {
    render(<DepartmentsTable departments={[department]} users={[]} canManage={false} />, {
      wrapper,
    })

    expect(screen.queryByText('Действия')).toBeNull()
    expect(screen.queryByText('—')).toBeNull()
  })

  it('показывает колонку действий при canManage', () => {
    render(<DepartmentsTable departments={[department]} users={[]} canManage />, { wrapper })

    expect(screen.getByText('Действия')).toBeInTheDocument()
  })
})
