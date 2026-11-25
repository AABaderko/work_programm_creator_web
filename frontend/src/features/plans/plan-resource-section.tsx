import { useState } from 'react'
import { ChevronDown, ChevronRight } from 'lucide-react'
import { DeleteDirectoryDialog } from '@/features/directories/delete-directory-dialog'
import { PlanCreateDialog } from '@/features/plans/plan-create-dialog'
import { PlanEditDialog } from '@/features/plans/plan-edit-dialog'
import type { PlanFormValues, PlanResourceSectionProps } from '@/features/plans/resource-types'
import { Button } from '@/shared/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/ui/card'
import { Spinner } from '@/shared/ui/spinner'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/shared/ui/table'
function formatCell(value: unknown): string {
  if (value === null || value === undefined || value === '') return '—'
  return String(value)
}
interface HierarchyNode<TRow> {
  row: TRow
  children: HierarchyNode<TRow>[]
}
function buildHierarchy<TRow>(
  rows: TRow[],
  getKey: (row: TRow) => string,
  getParentKey: (row: TRow) => string | null,
): HierarchyNode<TRow>[] {
  const nodes = new Map<string, HierarchyNode<TRow>>()
  const parentByKey = new Map<string, string | null>()
  for (const row of rows) {
    const key = getKey(row)
    nodes.set(key, { row, children: [] })
    parentByKey.set(key, getParentKey(row))
  }
  const roots: HierarchyNode<TRow>[] = []
  for (const row of rows) {
    const key = getKey(row)
    const node = nodes.get(key)
    if (node === undefined) continue
    // Проверяем цикл по цепочке родителей, но прикрепляем к ближайшему родителю.
    let ancestorKey = parentByKey.get(key) ?? null
    const seen = new Set<string>([key])
    while (ancestorKey !== null && nodes.has(ancestorKey) && !seen.has(ancestorKey)) {
      seen.add(ancestorKey)
      ancestorKey = parentByKey.get(ancestorKey) ?? null
    }
    const cyclic = ancestorKey !== null && seen.has(ancestorKey)
    const parentKey = parentByKey.get(key) ?? null
    const parent = cyclic || parentKey === null ? undefined : nodes.get(parentKey)
    if (parent !== undefined && parent !== node) {
      parent.children.push(node)
    } else {
      roots.push(node)
    }
  }
  return roots
}
/** Таблица справочника с созданием, редактированием и удалением для admin/manager. */
export function PlanResourceSection<TRow, TForm extends PlanFormValues>({
  config,
  rows,
  canManage,
  headerExtra,
  isPending = false,
  onCreate,
  onUpdate,
  onDelete,
}: PlanResourceSectionProps<TRow, TForm>): JSX.Element {
  const [collapsed, setCollapsed] = useState<Set<string>>(() => new Set())
  const toggleCollapsed = (key: string): void => {
    setCollapsed((previous) => {
      const next = new Set(previous)
      if (next.has(key)) next.delete(key)
      else next.add(key)
      return next
    })
  }
  const renderActions = (row: TRow, rowId: string, rowLabel: string): JSX.Element | null => {
    if (!canManage) return null
    return (
      <div className="flex justify-end gap-1">
        {config.canEdit !== false ? (
          <PlanEditDialog<TRow, TForm>
            config={config}
            row={row}
            isPending={isPending}
            onSubmit={onUpdate}
          />
        ) : null}
        <DeleteDirectoryDialog
          entityLabel={config.deleteLabel}
          name={rowLabel}
          successMessage="Запись удалена"
          errorMessage="Не удалось удалить запись"
          isPending={isPending}
          ariaLabel={`Удалить ${rowLabel}`}
          onConfirm={() => onDelete(rowId)}
        />
      </div>
    )
  }
  const hierarchy =
    config.getParentKey === undefined
      ? null
      : buildHierarchy(rows, config.getRowId, config.getParentKey)
  const renderNode = (node: HierarchyNode<TRow>, depth: number): JSX.Element => {
    const rowId = config.getRowId(node.row)
    const rowLabel = config.getRowLabel(node.row)
    const hasChildren = node.children.length > 0
    const isCollapsed = collapsed.has(rowId)
    return (
      <li key={rowId} role="treeitem" aria-expanded={hasChildren ? !isCollapsed : undefined}>
        <div
          className="flex items-center gap-2 rounded-md py-1 pr-2 hover:bg-accent"
          style={{ paddingLeft: 8 + depth * 24 }}
        >
          {hasChildren ? (
            <Button
              type="button"
              variant="ghost"
              size="icon"
              className="h-6 w-6 shrink-0"
              aria-label={isCollapsed ? `Развернуть ${rowLabel}` : `Свернуть ${rowLabel}`}
              onClick={() => toggleCollapsed(rowId)}
            >
              {isCollapsed ? (
                <ChevronRight className="h-4 w-4" />
              ) : (
                <ChevronDown className="h-4 w-4" />
              )}
            </Button>
          ) : (
            <span className="h-6 w-6 shrink-0" />
          )}
          <span className="flex-1 text-sm font-medium">{rowLabel}</span>
          {renderActions(node.row, rowId, rowLabel)}
        </div>
        {hasChildren && !isCollapsed ? (
          <ul role="group">{node.children.map((child) => renderNode(child, depth + 1))}</ul>
        ) : null}
      </li>
    )
  }
  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <CardTitle className="text-xl">{config.title}</CardTitle>
            <CardDescription>{config.description ?? `Всего: ${rows.length}`}</CardDescription>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {headerExtra}
            {canManage ? (
              <PlanCreateDialog<TRow, TForm>
                config={config}
                isPending={isPending}
                onSubmit={onCreate}
              />
            ) : null}
          </div>
        </div>
      </CardHeader>
      <CardContent className="space-y-4">
        {isPending ? <Spinner label="Обновляем данные..." /> : null}
        {rows.length === 0 ? (
          <div className="rounded-md border border-dashed p-8 text-center text-sm text-muted-foreground">
            Записей пока нет
          </div>
        ) : hierarchy !== null ? (
          <ul role="tree" className="space-y-0.5">
            {hierarchy.map((node) => renderNode(node, 0))}
          </ul>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                {config.columns.map((column) => (
                  <TableHead key={column.columnId ?? column.key}>{column.label}</TableHead>
                ))}
                {canManage ? <TableHead className="text-right">Действия</TableHead> : null}
              </TableRow>
            </TableHeader>
            <TableBody>
              {rows.map((row) => {
                const rowId = config.getRowId(row)
                const rowLabel = config.getRowLabel(row)
                return (
                  <TableRow key={rowId}>
                    {config.columns.map((column) => (
                      <TableCell key={column.columnId ?? column.key}>
                        {column.render ? column.render(row) : formatCell(row[column.key])}
                      </TableCell>
                    ))}
                    {canManage ? (
                      <TableCell>{renderActions(row, rowId, rowLabel)}</TableCell>
                    ) : null}
                  </TableRow>
                )
              })}
            </TableBody>
          </Table>
        )}
      </CardContent>
    </Card>
  )
}
