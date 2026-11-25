import { fireEvent, render, screen, within } from '@testing-library/react'
import { z } from 'zod'
import { PlanResourceSection } from '@/features/plans/plan-resource-section'
import type { PlanResourceConfig } from '@/features/plans/resource-types'
interface Row {
  id: string
  number: number
  code: string
  name: string
  parent: string | null
}
const config: PlanResourceConfig<Row, Record<string, string>> = {
  title: 'Разделы',
  description: 'Иерархия разделов',
  entityLabel: 'Раздел',
  deleteLabel: 'раздел',
  fields: [],
  columns: [],
  schema: z.record(z.string()),
  emptyValues: {},
  toFormValues: () => ({}),
  getRowId: (row) => row.id,
  getRowLabel: (row) => row.name,
  getParentKey: (row) => row.parent,
}
const rows: Row[] = [
  { id: 'root', number: 2, code: 'ОП', name: 'Родитель', parent: null },
  { id: 'child', number: 3001, code: 'ПМ.01', name: 'Дочка', parent: 'root' },
  { id: 'other', number: 13, code: 'НО', name: 'Второй', parent: null },
]
describe('PlanResourceSection hierarchy', () => {
  it('renders rows as a tree without number and code columns', () => {
    render(
      <PlanResourceSection
        config={config}
        rows={rows}
        canManage={false}
        onCreate={async () => undefined}
        onUpdate={async () => undefined}
        onDelete={async () => undefined}
      />,
    )
    const items = screen.getAllByRole('treeitem')
    expect(items).toHaveLength(3)
    expect(within(items[0] as HTMLElement).getByText('Родитель')).toBeInTheDocument()
    expect(within(items[0] as HTMLElement).getByText('Дочка')).toBeInTheDocument()
    expect(screen.queryByText('№')).toBeNull()
    expect(screen.queryByText('Код')).toBeNull()
    expect(screen.getByText('Дочка').closest('div')).toHaveStyle({ paddingLeft: '32px' })
  })
  it('collapses and expands child rows', () => {
    render(
      <PlanResourceSection
        config={config}
        rows={rows}
        canManage={false}
        onCreate={async () => undefined}
        onUpdate={async () => undefined}
        onDelete={async () => undefined}
      />,
    )
    fireEvent.click(screen.getByRole('button', { name: 'Свернуть Родитель' }))
    expect(screen.queryByText('Дочка')).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: 'Развернуть Родитель' }))
    expect(screen.getByText('Дочка')).toBeInTheDocument()
  })
})
