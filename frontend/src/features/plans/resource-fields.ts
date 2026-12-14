import type { PlanColumn, PlanFieldDescriptor } from '@/features/plans/resource-types'
import { numberOrNull } from '@/shared/lib/form-fields'

export interface NamedLabel {
  name: string
  label: string
  placeholder?: string
}

/** Числовые поля формы (часы) по описанию полей сущности. */
export function hourDescriptors(fields: readonly NamedLabel[]): PlanFieldDescriptor[] {
  return fields.map((field) => ({
    name: field.name,
    label: field.label,
    kind: 'number',
    placeholder: field.placeholder,
  }))
}

/** Табличные колонки для всех часовых полей сущности. */
export function hourColumns<TRow>(fields: readonly NamedLabel[]): Array<PlanColumn<TRow>> {
  return fields.map((field) => ({
    key: field.name as unknown as keyof TRow & string,
    label: field.label,
  }))
}

export function numberString(value: number | null | undefined): string {
  return value == null ? '' : String(value)
}

export function stringValue(value: string | null | undefined): string {
  return value ?? ''
}

/** Преобразование строковых значений часов в число/null для запроса к API. */
export function hoursPayload<T extends object>(
  values: Record<string, string>,
  fields: readonly NamedLabel[],
): T {
  const result: Record<string, number | null> = {}
  for (const field of fields) {
    result[field.name] = numberOrNull(values[field.name] ?? '')
  }
  return result as unknown as T
}

/** Проставление значений часов из записи в строковые поля формы. */
export function hoursToForm<TForm extends object>(
  row: object | null,
  fields: readonly NamedLabel[],
): TForm {
  const source = row as unknown as Record<string, unknown> | null
  const result: Record<string, string> = {}
  for (const field of fields) {
    const value = source?.[field.name]
    result[field.name] = typeof value === 'number' ? String(value) : ''
  }
  return result as unknown as TForm
}

/** Пустые строковые значения для перечисленных полей формы. */
export function emptyFields<TForm extends object>(fields: readonly NamedLabel[]): TForm {
  const result: Record<string, string> = {}
  for (const field of fields) result[field.name] = ''
  return result as unknown as TForm
}
