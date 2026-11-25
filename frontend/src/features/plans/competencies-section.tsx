import {
  useCompetenciesQuery,
  useCreateCompetencyMutation,
  useDeleteCompetencyMutation,
  useUpdateCompetencyMutation,
} from '@/entities/competency/hooks'
import { competencyFormSchema, type CompetencyFormValues } from '@/entities/competency/schema'
import type { Competency } from '@/entities/competency/types'
import { PlanResourceSection } from '@/features/plans/plan-resource-section'
import type { PlanResourceConfig } from '@/features/plans/resource-types'

const config: PlanResourceConfig<Competency, CompetencyFormValues> = {
  title: 'Компетенции',
  description: 'Индекс и наименование компетенции',
  entityLabel: 'Компетенция',
  deleteLabel: 'компетенцию',
  fields: [
    { name: 'index', label: 'Индекс', kind: 'text' },
    { name: 'name', label: 'Наименование', kind: 'text' },
    { name: 'code', label: 'Уникальный номер', kind: 'number' },
  ],
  columns: [
    { key: 'index', label: 'Индекс' },
    { key: 'name', label: 'Наименование' },
  ],
  schema: competencyFormSchema,
  emptyValues: { index: '', name: '', code: '' },
  toFormValues: (row) => ({
    index: row?.index ?? '',
    name: row?.name ?? '',
    code: row ? String(row.code) : '',
  }),
  getRowId: (row) => row.id,
  getRowLabel: (row) => row.name,
}

interface CompetenciesSectionProps {
  planId: string
  canManage: boolean
}

export function CompetenciesSection({ planId, canManage }: CompetenciesSectionProps): JSX.Element {
  const listQuery = useCompetenciesQuery(planId)
  const createMutation = useCreateCompetencyMutation()
  const updateMutation = useUpdateCompetencyMutation()
  const deleteMutation = useDeleteCompetencyMutation()

  return (
    <PlanResourceSection<Competency, CompetencyFormValues>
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
          code: Number(values.code),
          index: values.index,
          name: values.name,
        })
      }}
      onUpdate={async (id, values) => {
        await updateMutation.mutateAsync({
          id,
          payload: { code: Number(values.code), index: values.index, name: values.name },
        })
      }}
      onDelete={async (id) => {
        await deleteMutation.mutateAsync(id)
      }}
    />
  )
}
