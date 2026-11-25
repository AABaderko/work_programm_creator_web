import { useState } from 'react'
import { useCompetenciesQuery } from '@/entities/competency/hooks'
import {
  useCreateDisciplineCompetencyMutation,
  useDeleteDisciplineCompetencyMutation,
  useDisciplineCompetenciesQuery,
  useDisciplinesQuery,
  useUpdateDisciplineCompetencyMutation,
} from '@/entities/discipline/hooks'
import {
  disciplineCompetencyFormSchema,
  type DisciplineCompetencyFormValues,
} from '@/entities/discipline/schema'
import type { DisciplineCompetency } from '@/entities/discipline/types'
import { PlanParentSelect } from '@/features/plans/plan-parent-select'
import { PlanResourceSection } from '@/features/plans/plan-resource-section'
import type { PlanResourceConfig } from '@/features/plans/resource-types'

interface DisciplineCompetenciesSectionProps {
  planId: string
  canManage: boolean
}

/** Связи выбранной дисциплины с компетенциями плана. */
export function DisciplineCompetenciesSection({
  planId,
  canManage,
}: DisciplineCompetenciesSectionProps): JSX.Element {
  const [selectedId, setSelectedId] = useState('')
  const disciplinesQuery = useDisciplinesQuery(planId)
  const competenciesQuery = useCompetenciesQuery(planId)
  const parents = disciplinesQuery.data?.items ?? []
  const disciplineId = selectedId || parents[0]?.id || ''
  const listQuery = useDisciplineCompetenciesQuery(disciplineId, Boolean(disciplineId))
  const createMutation = useCreateDisciplineCompetencyMutation()
  const updateMutation = useUpdateDisciplineCompetencyMutation()
  const deleteMutation = useDeleteDisciplineCompetencyMutation()

  const competencies = competenciesQuery.data?.items ?? []
  const competencyOptions = competencies.map((competency) => ({
    value: competency.id,
    label: `${competency.index} — ${competency.name}`,
  }))
  const competencyLabels = new Map(competencyOptions.map((option) => [option.value, option.label]))
  const competencyById = new Map(competencies.map((competency) => [competency.id, competency]))

  const config: PlanResourceConfig<DisciplineCompetency, DisciplineCompetencyFormValues> = {
    title: 'Компетенции дисциплин',
    description: 'Связи выбранной дисциплины с компетенциями плана',
    entityLabel: 'Связь с компетенцией',
    deleteLabel: 'связь с компетенцией',
    fields: [
      { name: 'competency_id', label: 'Компетенция', kind: 'select', options: competencyOptions },
    ],
    columns: [
      {
        key: 'competency_id',
        columnId: 'competency_index',
        label: 'Индекс',
        render: (row) => competencyById.get(row.competency_id)?.index ?? '—',
      },
      {
        key: 'competency_id',
        columnId: 'competency_name',
        label: 'Описание',
        render: (row) => competencyById.get(row.competency_id)?.name ?? '—',
      },
    ],
    schema: disciplineCompetencyFormSchema,
    emptyValues: { competency_id: '' },
    toFormValues: (row) => ({ competency_id: row?.competency_id ?? '' }),
    getRowId: (row) => row.id,
    getRowLabel: (row) => competencyLabels.get(row.competency_id) ?? row.competency_id,
  }

  return (
    <PlanResourceSection<DisciplineCompetency, DisciplineCompetencyFormValues>
      config={config}
      rows={listQuery.data?.items ?? []}
      canManage={canManage && Boolean(disciplineId)}
      headerExtra={
        <PlanParentSelect
          label="Дисциплина"
          options={parents.map((parent) => ({
            value: parent.id,
            label: parent.index ? `${parent.index} — ${parent.name}` : parent.name,
          }))}
          value={disciplineId}
          onChange={setSelectedId}
        />
      }
      isPending={
        disciplinesQuery.isPending ||
        competenciesQuery.isPending ||
        listQuery.isPending ||
        createMutation.isPending ||
        updateMutation.isPending ||
        deleteMutation.isPending
      }
      onCreate={async (values) => {
        await createMutation.mutateAsync({
          discipline_id: disciplineId,
          competency_id: values.competency_id,
        })
      }}
      onUpdate={async (id, values) => {
        await updateMutation.mutateAsync({
          id,
          disciplineId,
          payload: { competency_id: values.competency_id },
        })
      }}
      onDelete={async (id) => {
        await deleteMutation.mutateAsync({ id, disciplineId })
      }}
    />
  )
}
