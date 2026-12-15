import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import type { ReactNode } from 'react'
import { describe, expect, it, vi } from 'vitest'

const mutateMock = vi.fn()

vi.mock('@/entities/cmk/hooks', () => ({
  useCmksQuery: () => ({ data: [] }),
  useUpdateCmkMutation: () => ({ mutateAsync: mutateMock }),
}))
vi.mock('@/entities/position/hooks', () => ({
  usePositionsQuery: () => ({ data: [] }),
}))
vi.mock('@/entities/role/hooks', () => ({
  useRolesQuery: () => ({ data: [] }),
}))
vi.mock('@/entities/user/hooks', () => ({
  useUpdateUserMutation: () => ({ mutateAsync: mutateMock, isPending: false }),
  useDeleteUserMutation: () => ({ mutateAsync: mutateMock, isPending: false }),
}))

import type { User } from '@/entities/user/types'
import { UsersTable } from '@/features/users/users-table'

const user: User = {
  id: 'user-1',
  login: 'viewer',
  email: 'viewer@example.com',
  last_name: 'Наблюдатель',
  first_name: 'Наблюдатель',
  patronymic: null,
  full_name: 'Наблюдатель Наблюдатель',
  short_name: 'Наблюдатель Н.',
  doc_name: 'Н. Наблюдатель',
  is_active: true,
  is_superuser: false,
  is_verified: false,
  role: {
    id: 'role-1',
    code: 'user',
    name: 'Пользователь',
    description: null,
    permissions: ['plans:read'],
    is_system: true,
  },
  position: { id: 'pos-1', code: 'DIR', name: 'Директор', is_system: true },
  cmk: { id: 'cmk-1', code: 'АИТ', name: 'ЦМК АИТ', chair: null, is_system: true },
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
}

function wrapper({ children }: { children: ReactNode }): JSX.Element {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
}

describe('UsersTable', () => {
  it('скрывает колонку действий, когда нет прав на изменение', () => {
    render(<UsersTable users={[user]} canEdit={false} canDelete={false} />, { wrapper })

    expect(screen.queryByText('Действия')).toBeNull()
    expect(screen.queryByText('—')).toBeNull()
  })

  it('показывает колонку действий, когда есть право изменения', () => {
    render(<UsersTable users={[user]} canEdit canDelete={false} />, { wrapper })

    expect(screen.getByText('Действия')).toBeInTheDocument()
  })

  it('показывает краткое наименование ЦМК', () => {
    render(<UsersTable users={[user]} canEdit={false} canDelete={false} />, { wrapper })

    expect(screen.getByText('АИТ')).toBeInTheDocument()
    expect(screen.queryByText('ЦМК АИТ')).toBeNull()
  })

  it('показывает краткую запись ФИО («Фамилия И.О.»)', () => {
    render(<UsersTable users={[user]} canEdit={false} canDelete={false} />, { wrapper })

    expect(screen.getByText('Наблюдатель Н.')).toBeInTheDocument()
  })
})
