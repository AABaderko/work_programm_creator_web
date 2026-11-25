import {
  useBaseSectionsQuery,
  useCreateBaseSectionMutation,
  useDeleteBaseSectionMutation,
  useUpdateBaseSectionMutation,
} from '@/entities/baseSection/hooks'
import { baseSectionFormSchema, type BaseSectionFormValues } from '@/entities/baseSection/schema'
import type { BaseSection } from '@/entities/baseSection/types'
import { PlanResourceSection } from '@/features/plans/plan-resource-section'
import type { PlanResourceConfig } from '@/features/plans/resource-types'
import { numberOrNull } from '@/shared/lib/form-fields'
import { sectionLabel } from '@/shared/lib/section-label'
interface BaseSectionsSectionProps {
  canManage: boolean
}
/** Постоянный справочник базовых разделов в порядке, заданном структурой плана. */
export function BaseSectionsSection({ canManage }: BaseSectionsSectionProps): JSX.Element {
  const listQuery = useBaseSectionsQuery()
  const createMutation = useCreateBaseSectionMutation()
  const updateMutation = useUpdateBaseSectionMutation()
  const deleteMutation = useDeleteBaseSectionMutation()
  const baseSections = listQuery.data ?? []
  const config: PlanResourceConfig<BaseSection, BaseSectionFormValues> = {
    title: 'Базовые разделы',
    description: 'Иерархия постоянных разделов: наименование и подчинённость',
    entityLabel: 'Базовый раздел',
    deleteLabel: 'базовый раздел',
    fields: [
      { name: 'id', label: 'Код из файла', kind: 'number' },
      { name: 'name', label: 'Наименование', kind: 'text' },
      { name: 'code', label: 'Код', kind: 'text' },
      {
        name: 'parent_id',
        label: 'Группа',
        kind: 'select',
        options: baseSections.map((section) => ({
          value: String(section.id),
          label: sectionLabel(section.code, section.name),
        })),
      },
    ],
    editFields: [
      { name: 'name', label: 'Наименование', kind: 'text' },
      { name: 'code', label: 'Код', kind: 'text' },
      {
        name: 'parent_id',
        label: 'Группа',
        kind: 'select',
        options: baseSections.map((section) => ({
          value: String(section.id),
          label: sectionLabel(section.code, section.name),
        })),
      },
    ],
    columns: [],
    schema: baseSectionFormSchema,
    emptyValues: { id: '', name: '', code: '', parent_id: '' },
    toFormValues: (row) => ({
      id: row ? String(row.id) : '',
      name: row?.name ?? '',
      code: row?.code ?? '',
      parent_id: row?.parent_id == null ? '' : String(row.parent_id),
    }),
    getRowId: (row) => String(row.id),
    getRowLabel: (row) => sectionLabel(row.code, row.name),
    getParentKey: (row) => (row.parent_id === null ? null : String(row.parent_id)),
  }
  return (
    <PlanResourceSection<BaseSection, BaseSectionFormValues>
      config={config}
      rows={baseSections}
      canManage={canManage}
      isPending={
        listQuery.isPending ||
        createMutation.isPending ||
        updateMutation.isPending ||
        deleteMutation.isPending
      }
      onCreate={async (values) => {
        await createMutation.mutateAsync({
          id: Number(values.id),
          name: values.name,
          code: values.code,
          parent_id: numberOrNull(values.parent_id),
        })
      }}
      onUpdate={async (id, values) => {
        await updateMutation.mutateAsync({
          id: Number(id),
          payload: {
            name: values.name,
            code: values.code,
            parent_id: numberOrNull(values.parent_id),
          },
        })
      }}
      onDelete={async (id) => {
        await deleteMutation.mutateAsync(Number(id))
      }}
    />
  )
}
