import { useState } from 'react'
import {
  useCreateDisciplineSemesterMutation,
  useDeleteDisciplineSemesterMutation,
  useDisciplineSemestersQuery,
  useDisciplinesQuery,
  useUpdateDisciplineSemesterMutation,
} from '@/entities/discipline/hooks'
import {
  DISCIPLINE_SEMESTER_HOUR_FIELDS,
  disciplineSemesterFormSchema,
  type DisciplineSemesterFormValues,
} from '@/entities/discipline/schema'
import type { DisciplineSemester, SemesterHours } from '@/entities/discipline/types'
import { PlanParentSelect } from '@/features/plans/plan-parent-select'
import { PlanResourceSection } from '@/features/plans/plan-resource-section'
import type { PlanResourceConfig } from '@/features/plans/resource-types'
import {
  emptyFields,
  hourDescriptors,
  hoursPayload,
  hoursToForm,
} from '@/features/plans/resource-fields'

interface DisciplineSemestersSectionProps {
  planId: string
  canManage: boolean
}

/** Семестры выбранной дисциплины (часы по семестрам). */
export function DisciplineSemestersSection({
  planId,
  canManage,
}: DisciplineSemestersSectionProps): JSX.Element {
  const [selectedId, setSelectedId] = useState('')
  const disciplinesQuery = useDisciplinesQuery(planId)
  const parents = disciplinesQuery.data?.items ?? []
  const disciplineId = selectedId || parents[0]?.id || ''
  const listQuery = useDisciplineSemestersQuery(disciplineId, Boolean(disciplineId))
  const createMutation = useCreateDisciplineSemesterMutation()
  const updateMutation = useUpdateDisciplineSemesterMutation()
  const deleteMutation = useDeleteDisciplineSemesterMutation()

  const config: PlanResourceConfig<DisciplineSemester, DisciplineSemesterFormValues> = {
    title: 'Семестры дисциплин',
    description: 'Часы по семестрам выбранной дисциплины',
    entityLabel: 'Семестр дисциплины',
    deleteLabel: 'семестр дисциплины',
    fields: [
      { name: 'number', label: 'Номер семестра', kind: 'number' },
      ...hourDescriptors(DISCIPLINE_SEMESTER_HOUR_FIELDS),
    ],
    columns: [
      { key: 'number', label: 'Семестр' },
      { key: 'total_hours', label: 'Всего часов' },
      { key: 'lecture_hours', label: 'Лекции' },
      { key: 'practice_hours', label: 'Практика' },
    ],
    schema: disciplineSemesterFormSchema,
    emptyValues: {
      ...emptyFields<DisciplineSemesterFormValues>(DISCIPLINE_SEMESTER_HOUR_FIELDS),
      number: '',
    },
    toFormValues: (row) => ({
      ...hoursToForm<DisciplineSemesterFormValues>(row, DISCIPLINE_SEMESTER_HOUR_FIELDS),
      number: row ? String(row.number) : '',
    }),
    getRowId: (row) => row.id,
    getRowLabel: (row) => `Семестр ${row.number}`,
  }

  return (
    <PlanResourceSection<DisciplineSemester, DisciplineSemesterFormValues>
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
        listQuery.isPending ||
        createMutation.isPending ||
        updateMutation.isPending ||
        deleteMutation.isPending
      }
      onCreate={async (values) => {
        await createMutation.mutateAsync({
          discipline_id: disciplineId,
          number: Number(values.number),
          ...hoursPayload<SemesterHours>(values, DISCIPLINE_SEMESTER_HOUR_FIELDS),
        })
      }}
      onUpdate={async (id, values) => {
        await updateMutation.mutateAsync({
          id,
          disciplineId,
          payload: {
            number: Number(values.number),
            ...hoursPayload<SemesterHours>(values, DISCIPLINE_SEMESTER_HOUR_FIELDS),
          },
        })
      }}
      onDelete={async (id) => {
        await deleteMutation.mutateAsync({ id, disciplineId })
      }}
    />
  )
}
