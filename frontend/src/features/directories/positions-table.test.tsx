import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import type { ReactNode } from 'react'
import { describe, expect, it } from 'vitest'
import type { Position } from '@/entities/position/types'
import { PositionsTable } from '@/features/directories/positions-table'

const position: Position = {
  id: 'pos-1',
  code: 'DIR',
  name: 'Директор',
  is_system: true,
}

function wrapper({ children }: { children: ReactNode }): JSX.Element {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
}

describe('PositionsTable', () => {
  it('скрывает колонку действий, когда нет доступных действий', () => {
    render(<PositionsTable positions={[position]} canManage={false} />, { wrapper })

    expect(screen.queryByText('Действия')).toBeNull()
    expect(screen.queryByText('—')).toBeNull()
  })

  it('показывает колонку действий при canManage', () => {
    render(<PositionsTable positions={[position]} canManage />, { wrapper })

    expect(screen.getByText('Действия')).toBeInTheDocument()
  })
})
