import {
  useCreateDisciplineMutation,
  useDeleteDisciplineMutation,
  useDisciplinesQuery,
  useUpdateDisciplineMutation,
} from '@/entities/discipline/hooks'
import {
  DISCIPLINE_HOUR_FIELDS,
  disciplineFormSchemaForSections,
  type DisciplineFormValues,
} from '@/entities/discipline/schema'
import type { Discipline, DisciplineHours } from '@/entities/discipline/types'
import { isProfessionalTrainingSection } from '@/entities/planSection/schema'
import { usePlanSectionsQuery } from '@/entities/planSection/hooks'
import { PlanResourceSection } from '@/features/plans/plan-resource-section'
import type { PlanResourceConfig } from '@/features/plans/resource-types'
import {
  emptyFields,
  hourDescriptors,
  hoursPayload,
  hoursToForm,
  stringValue,
} from '@/features/plans/resource-fields'

interface DisciplinesSectionProps {
  planId: string
  canManage: boolean
}

/** Дисциплины выбранного учебного плана со всеми часами для сверки. */
export function DisciplinesSection({ planId, canManage }: DisciplinesSectionProps): JSX.Element {
  const listQuery = useDisciplinesQuery(planId)
  const sectionsQuery = usePlanSectionsQuery(planId)
  const createMutation = useCreateDisciplineMutation()
  const updateMutation = useUpdateDisciplineMutation()
  const deleteMutation = useDeleteDisciplineMutation()

  const sectionOptions = (sectionsQuery.data?.items ?? []).map((section) => ({
    value: section.id,
    label: `${section.code} — ${section.name}`,
  }))
  const professionalSectionIds = new Set(
    (sectionsQuery.data?.items ?? [])
      .filter(isProfessionalTrainingSection)
      .map((section) => section.id),
  )
  const schema = disciplineFormSchemaForSections(professionalSectionIds)

  const config: PlanResourceConfig<Discipline, DisciplineFormValues> = {
    title: 'Дисциплины',
    description: 'Индекс, раздел и часы дисциплин для сверки с файлом плана',
    entityLabel: 'Дисциплина',
    deleteLabel: 'дисциплину',
    fields: [
      { name: 'section_id', label: 'Раздел плана', kind: 'select', options: sectionOptions },
      { name: 'index', label: 'Индекс', kind: 'text' },
      { name: 'name', label: 'Наименование', kind: 'text' },
      ...hourDescriptors(DISCIPLINE_HOUR_FIELDS),
    ],
    columns: [
      { key: 'index', label: 'Индекс' },
      { key: 'name', label: 'Наименование' },
      { key: 'total_hours', label: 'Всего часов' },
      { key: 'self_study_hours', label: 'Самостоятельно' },
      { key: 'variative_hours', label: 'Вариативная часть' },
      {
        key: 'is_variative',
        label: 'Часть',
        columnId: 'discipline_part',
        render: (row) => (row.is_variative ? 'Вариативная' : 'Обязательная'),
      },
    ],
    schema,
    emptyValues: {
      ...emptyFields<DisciplineFormValues>(DISCIPLINE_HOUR_FIELDS),
      section_id: '',
      index: '',
      name: '',
    },
    toFormValues: (row) => ({
      ...hoursToForm<DisciplineFormValues>(row, DISCIPLINE_HOUR_FIELDS),
      section_id: stringValue(row?.section_id),
      index: stringValue(row?.index),
      name: row?.name ?? '',
    }),
    getRowId: (row) => row.id,
    getRowLabel: (row) => row.name,
  }

  return (
    <PlanResourceSection<Discipline, DisciplineFormValues>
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
          ...hoursPayload<DisciplineHours>(values, DISCIPLINE_HOUR_FIELDS),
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
            ...hoursPayload<DisciplineHours>(values, DISCIPLINE_HOUR_FIELDS),
          },
        })
      }}
      onDelete={async (id) => {
        await deleteMutation.mutateAsync({ id, planId })
      }}
    />
  )
}
