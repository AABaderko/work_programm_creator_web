import {
  useCreatePlanSectionMutation,
  useDeletePlanSectionMutation,
  usePlanSectionsQuery,
  useUpdatePlanSectionMutation,
} from '@/entities/planSection/hooks'
import { planSectionFormSchema, type PlanSectionFormValues } from '@/entities/planSection/schema'
import type { PlanSection } from '@/entities/planSection/types'
import { PlanResourceSection } from '@/features/plans/plan-resource-section'
import type { PlanResourceConfig } from '@/features/plans/resource-types'
import { numberOrNull } from '@/shared/lib/form-fields'
import { sectionLabel } from '@/shared/lib/section-label'
interface PlanSectionsSectionProps {
  planId: string
  canManage: boolean
}
/** Разделы выбранного учебного плана в порядке появления в файле. */
export function PlanSectionsSection({ planId, canManage }: PlanSectionsSectionProps): JSX.Element {
  const listQuery = usePlanSectionsQuery(planId)
  const createMutation = useCreatePlanSectionMutation()
  const updateMutation = useUpdatePlanSectionMutation()
  const deleteMutation = useDeletePlanSectionMutation()
  const planSections = listQuery.data?.items ?? []
  // Группа хранит код раздела плана, а дерево строим по идентификаторам его записей.
  const idByNumber = new Map(planSections.map((section) => [section.number, section.id]))
  const groupOptions = planSections.map((section) => ({
    value: String(section.number),
    label: sectionLabel(section.code, section.name),
  }))
  const config: PlanResourceConfig<PlanSection, PlanSectionFormValues> = {
    title: 'Разделы учебного плана',
    description: 'Иерархия разделов в порядке их появления в файле учебного плана',
    entityLabel: 'Раздел плана',
    deleteLabel: 'раздел плана',
    fields: [
      { name: 'number', label: 'Номер', kind: 'number' },
      { name: 'name', label: 'Наименование', kind: 'text' },
      { name: 'code', label: 'Код', kind: 'text' },
      { name: 'group_code', label: 'Группа', kind: 'select', options: groupOptions },
    ],
    columns: [],
    schema: planSectionFormSchema,
    emptyValues: { number: '', name: '', code: '', group_code: '' },
    toFormValues: (row) => ({
      number: row ? String(row.number) : '',
      name: row?.name ?? '',
      code: row?.code ?? '',
      group_code: row?.group_code == null ? '' : String(row.group_code),
    }),
    getRowId: (row) => row.id,
    getRowLabel: (row) => sectionLabel(row.code, row.name),
    getParentKey: (row) =>
      row.group_code === null ? null : (idByNumber.get(row.group_code) ?? null),
  }
  return (
    <PlanResourceSection<PlanSection, PlanSectionFormValues>
      config={config}
      rows={planSections}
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
          number: Number(values.number),
          name: values.name,
          code: values.code,
          group_code: numberOrNull(values.group_code),
        })
      }}
      onUpdate={async (id, values) => {
        await updateMutation.mutateAsync({
          id,
          payload: {
            number: Number(values.number),
            name: values.name,
            code: values.code,
            group_code: numberOrNull(values.group_code),
          },
        })
      }}
      onDelete={async (id) => {
        await deleteMutation.mutateAsync(id)
      }}
    />
  )
}
