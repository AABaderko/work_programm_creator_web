import { useState } from 'react'
import { useCompetenciesQuery } from '@/entities/competency/hooks'
import {
  useCreatePracticeCompetencyMutation,
  useDeletePracticeCompetencyMutation,
  usePracticeCompetenciesQuery,
  usePracticesQuery,
  useUpdatePracticeCompetencyMutation,
} from '@/entities/practice/hooks'
import {
  practiceCompetencyFormSchema,
  type PracticeCompetencyFormValues,
} from '@/entities/practice/schema'
import type { PracticeCompetency } from '@/entities/practice/types'
import { PlanParentSelect } from '@/features/plans/plan-parent-select'
import { PlanResourceSection } from '@/features/plans/plan-resource-section'
import type { PlanResourceConfig } from '@/features/plans/resource-types'

interface PracticeCompetenciesSectionProps {
  planId: string
  canManage: boolean
}

/** Связи выбранной практики с компетенциями плана. */
export function PracticeCompetenciesSection({
  planId,
  canManage,
}: PracticeCompetenciesSectionProps): JSX.Element {
  const [selectedId, setSelectedId] = useState('')
  const practicesQuery = usePracticesQuery(planId)
  const competenciesQuery = useCompetenciesQuery(planId)
  const parents = practicesQuery.data?.items ?? []
  const practiceId = selectedId || parents[0]?.id || ''
  const listQuery = usePracticeCompetenciesQuery(practiceId, Boolean(practiceId))
  const createMutation = useCreatePracticeCompetencyMutation()
  const updateMutation = useUpdatePracticeCompetencyMutation()
  const deleteMutation = useDeletePracticeCompetencyMutation()

  const competencies = competenciesQuery.data?.items ?? []
  const competencyOptions = competencies.map((competency) => ({
    value: competency.id,
    label: `${competency.index} — ${competency.name}`,
  }))
  const competencyLabels = new Map(competencyOptions.map((option) => [option.value, option.label]))
  const competencyById = new Map(competencies.map((competency) => [competency.id, competency]))

  const config: PlanResourceConfig<PracticeCompetency, PracticeCompetencyFormValues> = {
    title: 'Компетенции практик',
    description: 'Связи выбранной практики с компетенциями плана',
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
    schema: practiceCompetencyFormSchema,
    emptyValues: { competency_id: '' },
    toFormValues: (row) => ({ competency_id: row?.competency_id ?? '' }),
    getRowId: (row) => row.id,
    getRowLabel: (row) => competencyLabels.get(row.competency_id) ?? row.competency_id,
  }

  return (
    <PlanResourceSection<PracticeCompetency, PracticeCompetencyFormValues>
      config={config}
      rows={listQuery.data?.items ?? []}
      canManage={canManage && Boolean(practiceId)}
      headerExtra={
        <PlanParentSelect
          label="Практика"
          options={parents.map((parent) => ({
            value: parent.id,
            label: parent.index ? `${parent.index} — ${parent.name}` : parent.name,
          }))}
          value={practiceId}
          onChange={setSelectedId}
        />
      }
      isPending={
        practicesQuery.isPending ||
        competenciesQuery.isPending ||
        listQuery.isPending ||
        createMutation.isPending ||
        updateMutation.isPending ||
        deleteMutation.isPending
      }
      onCreate={async (values) => {
        await createMutation.mutateAsync({
          practice_id: practiceId,
          competency_id: values.competency_id,
        })
      }}
      onUpdate={async (id, values) => {
        await updateMutation.mutateAsync({
          id,
          practiceId,
          payload: { competency_id: values.competency_id },
        })
      }}
      onDelete={async (id) => {
        await deleteMutation.mutateAsync({ id, practiceId })
      }}
    />
  )
}
