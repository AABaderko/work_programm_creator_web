import { usePlanSectionsQuery } from '@/entities/planSection/hooks'
import {
  useCreatePracticeMutation,
  useDeletePracticeMutation,
  usePracticesQuery,
  useUpdatePracticeMutation,
} from '@/entities/practice/hooks'
import { practiceFormSchema, type PracticeFormValues } from '@/entities/practice/schema'
import type { Practice } from '@/entities/practice/types'
import { PlanResourceSection } from '@/features/plans/plan-resource-section'
import type { PlanResourceConfig } from '@/features/plans/resource-types'
import { numberString, stringValue } from '@/features/plans/resource-fields'
import { numberOrNull } from '@/shared/lib/form-fields'

interface PracticesSectionProps {
  planId: string
  canManage: boolean
}

/** Практики выбранного учебного плана. */
export function PracticesSection({ planId, canManage }: PracticesSectionProps): JSX.Element {
  const listQuery = usePracticesQuery(planId)
  const sectionsQuery = usePlanSectionsQuery(planId)
  const createMutation = useCreatePracticeMutation()
  const updateMutation = useUpdatePracticeMutation()
  const deleteMutation = useDeletePracticeMutation()

  const sectionOptions = (sectionsQuery.data?.items ?? []).map((section) => ({
    value: section.id,
    label: `${section.code} — ${section.name}`,
  }))

  const config: PlanResourceConfig<Practice, PracticeFormValues> = {
    title: 'Практики',
    description: 'Практики плана, их разделы и общая трудоёмкость',
    entityLabel: 'Практика',
    deleteLabel: 'практику',
    fields: [
      { name: 'section_id', label: 'Раздел плана', kind: 'select', options: sectionOptions },
      { name: 'index', label: 'Индекс', kind: 'text' },
      { name: 'name', label: 'Наименование', kind: 'text' },
      { name: 'total_hours', label: 'Всего часов', kind: 'number' },
    ],
    columns: [
      { key: 'index', label: 'Индекс' },
      { key: 'name', label: 'Наименование' },
      { key: 'total_hours', label: 'Всего часов' },
    ],
    schema: practiceFormSchema,
    emptyValues: { section_id: '', index: '', name: '', total_hours: '' },
    toFormValues: (row) => ({
      section_id: stringValue(row?.section_id),
      index: stringValue(row?.index),
      name: row?.name ?? '',
      total_hours: numberString(row?.total_hours),
    }),
    getRowId: (row) => row.id,
    getRowLabel: (row) => row.name,
  }

  return (
    <PlanResourceSection<Practice, PracticeFormValues>
      config={config}
      rows={listQuery.data?.items ?? []}
      canManage={canManage}
      isPending={
        listQuery.isPending ||
        createMutation.isPending ||
        updateMutation.isPending ||
        deleteMutation.isPending
      }
      onCreate={async (values) => {
        await createMutation.mutateAsync({
          plan_id: planId,
          section_id: values.section_id || null,
          index: values.index || null,
          name: values.name,
          total_hours: numberOrNull(values.total_hours),
        })
      }}
      onUpdate={async (id, values) => {
        await updateMutation.mutateAsync({
          id,
          planId,
          payload: {
            section_id: values.section_id || null,
            index: values.index || null,
            name: values.name,
            total_hours: numberOrNull(values.total_hours),
          },
        })
      }}
      onDelete={async (id) => {
        await deleteMutation.mutateAsync({ id, planId })
      }}
    />
  )
}
