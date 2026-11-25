import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import type { ReactNode } from 'react'
import { describe, expect, it } from 'vitest'
import type { Cmk } from '@/entities/cmk/types'
import { CmksTable } from '@/features/directories/cmks-table'

const cmk: Cmk = {
  id: 'cmk-1',
  code: 'АИТ',
  name: 'ЦМК АИТ',
  chair: null,
  is_system: true,
}

function wrapper({ children }: { children: ReactNode }): JSX.Element {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
}

describe('CmksTable', () => {
  it('скрывает колонку действий, когда нет доступных действий', () => {
    render(<CmksTable cmks={[cmk]} users={[]} canManage={false} />, { wrapper })

    expect(screen.queryByText('Действия')).toBeNull()
    expect(screen.queryByText('—')).toBeNull()
  })

  it('показывает колонку действий при canManage', () => {
    render(<CmksTable cmks={[cmk]} users={[]} canManage />, { wrapper })

    expect(screen.getByText('Действия')).toBeInTheDocument()
  })
})
