import { useState } from 'react'
import {
  useCreatePracticeSemesterMutation,
  useDeletePracticeSemesterMutation,
  usePracticeSemestersQuery,
  usePracticesQuery,
  useUpdatePracticeSemesterMutation,
} from '@/entities/practice/hooks'
import {
  practiceSemesterFormSchema,
  type PracticeSemesterFormValues,
} from '@/entities/practice/schema'
import type { PracticeSemester } from '@/entities/practice/types'
import { PlanParentSelect } from '@/features/plans/plan-parent-select'
import { PlanResourceSection } from '@/features/plans/plan-resource-section'
import type { PlanResourceConfig } from '@/features/plans/resource-types'
import { numberString } from '@/features/plans/resource-fields'
import { numberOrNull } from '@/shared/lib/form-fields'

interface PracticeSemestersSectionProps {
  planId: string
  canManage: boolean
}

/** Семестры выбранной практики: часы, недели и количество дней. */
export function PracticeSemestersSection({
  planId,
  canManage,
}: PracticeSemestersSectionProps): JSX.Element {
  const [selectedId, setSelectedId] = useState('')
  const practicesQuery = usePracticesQuery(planId)
  const parents = practicesQuery.data?.items ?? []
  const practiceId = selectedId || parents[0]?.id || ''
  const listQuery = usePracticeSemestersQuery(practiceId, Boolean(practiceId))
  const createMutation = useCreatePracticeSemesterMutation()
  const updateMutation = useUpdatePracticeSemesterMutation()
  const deleteMutation = useDeletePracticeSemesterMutation()

  const config: PlanResourceConfig<PracticeSemester, PracticeSemesterFormValues> = {
    title: 'Семестры практик',
    description: 'Часы, недели и дни для выбранной практики',
    entityLabel: 'Семестр практики',
    deleteLabel: 'семестр практики',
    fields: [
      { name: 'number', label: 'Номер семестра', kind: 'number' },
      { name: 'hours', label: 'Всего часов', kind: 'number' },
      { name: 'weeks', label: 'Недель', kind: 'number' },
      { name: 'cwe', label: 'Дней', kind: 'number' },
    ],
    columns: [
      { key: 'number', label: 'Семестр' },
      { key: 'hours', label: 'Часы' },
      { key: 'weeks', label: 'Недели' },
      { key: 'cwe', label: 'Дни' },
    ],
    schema: practiceSemesterFormSchema,
    emptyValues: { number: '', hours: '', weeks: '', cwe: '' },
    toFormValues: (row) => ({
      number: row ? String(row.number) : '',
      hours: numberString(row?.hours),
      weeks: numberString(row?.weeks),
      cwe: numberString(row?.cwe),
    }),
    getRowId: (row) => row.id,
    getRowLabel: (row) => `Семестр ${row.number}`,
  }

  return (
    <PlanResourceSection<PracticeSemester, PracticeSemesterFormValues>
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
        listQuery.isPending ||
        createMutation.isPending ||
        updateMutation.isPending ||
        deleteMutation.isPending
      }
      onCreate={async (values) => {
        await createMutation.mutateAsync({
          practice_id: practiceId,
          number: Number(values.number),
          hours: numberOrNull(values.hours),
          weeks: numberOrNull(values.weeks),
          cwe: numberOrNull(values.cwe),
        })
      }}
      onUpdate={async (id, values) => {
        await updateMutation.mutateAsync({
          id,
          practiceId,
          payload: {
            number: Number(values.number),
            hours: numberOrNull(values.hours),
            weeks: numberOrNull(values.weeks),
            cwe: numberOrNull(values.cwe),
          },
        })
      }}
      onDelete={async (id) => {
        await deleteMutation.mutateAsync({ id, practiceId })
      }}
    />
  )
}
