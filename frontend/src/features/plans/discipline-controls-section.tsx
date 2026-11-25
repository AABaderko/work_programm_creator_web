import { useState } from 'react'
import {
  useCreateDisciplineControlMutation,
  useDeleteDisciplineControlMutation,
  useDisciplineControlsQuery,
  useDisciplineSemestersQuery,
  useDisciplinesQuery,
  useUpdateDisciplineControlMutation,
} from '@/entities/discipline/hooks'
import {
  CONTROL_TYPE_OPTIONS,
  disciplineControlFormSchema,
  type DisciplineControlFormValues,
} from '@/entities/discipline/schema'
import type { ControlType, DisciplineControl } from '@/entities/discipline/types'
import { PlanParentSelect } from '@/features/plans/plan-parent-select'
import { PlanResourceSection } from '@/features/plans/plan-resource-section'
import type { PlanFieldOption, PlanResourceConfig } from '@/features/plans/resource-types'

interface DisciplineControlsSectionProps {
  planId: string
  canManage: boolean
}

/** Типы промежуточной аттестации для семестров выбранной дисциплины. */
export function DisciplineControlsSection({
  planId,
  canManage,
}: DisciplineControlsSectionProps): JSX.Element {
  const [selectedId, setSelectedId] = useState('')
  const disciplinesQuery = useDisciplinesQuery(planId)
  const parents = disciplinesQuery.data?.items ?? []
  const disciplineId = selectedId || parents[0]?.id || ''
  const listQuery = useDisciplineControlsQuery(disciplineId, Boolean(disciplineId))
  const semestersQuery = useDisciplineSemestersQuery(disciplineId, Boolean(disciplineId))
  const createMutation = useCreateDisciplineControlMutation()
  const updateMutation = useUpdateDisciplineControlMutation()
  const deleteMutation = useDeleteDisciplineControlMutation()

  const semesterOptions: PlanFieldOption[] = (semestersQuery.data?.items ?? []).map((semester) => ({
    value: semester.id,
    label: `Семестр ${semester.number}`,
  }))
  const semesterLabels = new Map(semesterOptions.map((option) => [option.value, option.label]))

  const config: PlanResourceConfig<DisciplineControl, DisciplineControlFormValues> = {
    title: 'Промежуточная аттестация',
    description: 'Тип аттестации для семестра выбранной дисциплины',
    entityLabel: 'Аттестация',
    deleteLabel: 'аттестацию',
    fields: [
      { name: 'semester_id', label: 'Семестр', kind: 'select', options: semesterOptions },
      {
        name: 'control_type',
        label: 'Тип аттестации',
        kind: 'select',
        options: CONTROL_TYPE_OPTIONS.map((option) => ({ ...option })),
      },
    ],
    columns: [
      {
        key: 'semester_id',
        label: 'Семестр',
        render: (row) => semesterLabels.get(row.semester_id) ?? row.semester_id,
      },
      { key: 'type_name', label: 'Тип' },
      { key: 'control_type', label: 'Код' },
    ],
    schema: disciplineControlFormSchema,
    emptyValues: { semester_id: '', control_type: '' },
    toFormValues: (row) => ({
      semester_id: row?.semester_id ?? '',
      control_type: row ? String(row.control_type) : '',
    }),
    getRowId: (row) => row.id,
    getRowLabel: (row) => row.type_name,
  }

  return (
    <PlanResourceSection<DisciplineControl, DisciplineControlFormValues>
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
        semestersQuery.isPending ||
        createMutation.isPending ||
        updateMutation.isPending ||
        deleteMutation.isPending
      }
      onCreate={async (values) => {
        await createMutation.mutateAsync({
          discipline_id: disciplineId,
          semester_id: values.semester_id,
          control_type: Number(values.control_type) as ControlType,
        })
      }}
      onUpdate={async (id, values) => {
        await updateMutation.mutateAsync({
          id,
          disciplineId,
          payload: {
            semester_id: values.semester_id,
            control_type: Number(values.control_type) as ControlType,
          },
        })
      }}
      onDelete={async (id) => {
        await deleteMutation.mutateAsync({ id, disciplineId })
      }}
    />
  )
}
