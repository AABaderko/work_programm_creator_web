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
  it('показывает нулевые часы и прочерк для отсутствующих', () => {
    interface HourRow {
      id: string
      total_hours: number | null
    }
    const hourConfig: PlanResourceConfig<HourRow, Record<string, string>> = {
      title: 'Часы',
      entityLabel: 'Час',
      deleteLabel: 'час',
      fields: [],
      columns: [{ key: 'total_hours', label: 'Всего часов' }],
      schema: z.record(z.string()),
      emptyValues: {},
      toFormValues: () => ({}),
      getRowId: (row) => row.id,
      getRowLabel: (row) => row.id,
    }
    render(
      <PlanResourceSection
        config={hourConfig}
        rows={[
          { id: 'zero', total_hours: 0 },
          { id: 'empty', total_hours: null },
        ]}
        canManage={false}
        onCreate={async () => undefined}
        onUpdate={async () => undefined}
        onDelete={async () => undefined}
      />,
    )
    const cells = screen.getAllByRole('cell')
    expect(cells).toHaveLength(2)
    expect(cells[0]?.textContent).toBe('0')
    expect(cells[1]?.textContent).toBe('—')
    expect(screen.queryByText('Действия')).toBeNull()
  })
  it('не показывает кнопку редактирования при canEdit: false', () => {
    interface LinkRow {
      id: string
    }
    const linkConfig: PlanResourceConfig<LinkRow, Record<string, string>> = {
      title: 'Связи',
      entityLabel: 'Связь',
      deleteLabel: 'связь',
      canEdit: false,
      fields: [],
      columns: [{ key: 'id', label: 'Запись' }],
      schema: z.record(z.string()),
      emptyValues: {},
      toFormValues: () => ({}),
      getRowId: (row) => row.id,
      getRowLabel: (row) => row.id,
    }
    render(
      <PlanResourceSection
        config={linkConfig}
        rows={[{ id: 'link-1' }]}
        canManage
        onCreate={async () => undefined}
        onUpdate={async () => undefined}
        onDelete={async () => undefined}
      />,
    )
    expect(screen.queryByRole('button', { name: /Редактировать/ })).toBeNull()
    expect(screen.getByRole('button', { name: 'Удалить link-1' })).toBeInTheDocument()
  })
})
