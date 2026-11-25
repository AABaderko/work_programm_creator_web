import type { ReactNode } from 'react'
import type { z } from 'zod'

/** Описание поля формы справочника учебного плана. */
export type PlanFieldKind = 'text' | 'number' | 'date' | 'datetime-local' | 'select'

export interface PlanFieldOption {
  value: string
  label: string
}

export interface PlanFieldDescriptor {
  name: string
  label: string
  kind: PlanFieldKind
  options?: PlanFieldOption[]
  placeholder?: string
}

export interface PlanColumn<TRow> {
  key: keyof TRow & string
  label: string
  /** Уникальный ключ колонки, если несколько колонок читают одно поле строки. */
  columnId?: string
  render?: (row: TRow) => string
}

/** Все значения форм — строки; преобразование к типам API делается в адаптерах фич. */
export type PlanFormValues = Record<string, string>

export interface PlanResourceConfig<TRow, TForm extends PlanFormValues> {
  title: string
  description?: string
  entityLabel: string
  deleteLabel: string
  fields: PlanFieldDescriptor[]
  editFields?: PlanFieldDescriptor[]
  /** false — только создание и удаление, без кнопки редактирования. */
  canEdit?: boolean
  columns: Array<PlanColumn<TRow>>
  schema: z.ZodType<TForm>
  emptyValues: TForm
  toFormValues: (row: TRow | null) => TForm
  getRowId: (row: TRow) => string
  getRowLabel: (row: TRow) => string
  /** Если задано, записи отображаются деревом по ссылке на родительскую запись. */
  getParentKey?: (row: TRow) => string | null
}

export interface PlanResourceSectionProps<TRow, TForm extends PlanFormValues> {
  config: PlanResourceConfig<TRow, TForm>
  rows: TRow[]
  canManage: boolean
  headerExtra?: ReactNode
  isPending?: boolean
  onCreate: (values: TForm) => Promise<void>
  onUpdate: (id: string, values: TForm) => Promise<void>
  onDelete: (id: string) => Promise<void>
}
