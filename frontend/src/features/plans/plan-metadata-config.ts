import {
  educationalPlanFormSchema,
  type EducationalPlanFormValues,
} from '@/entities/educationalPlan/schema'
import type { EducationalPlan } from '@/entities/educationalPlan/types'
import type { PlanResourceConfig } from '@/features/plans/resource-types'

/** Единое описание полей формы метаданных учебного плана. */
export const planMetadataConfig: PlanResourceConfig<EducationalPlan, EducationalPlanFormValues> = {
  title: 'Учебный план',
  entityLabel: 'Учебный план',
  deleteLabel: 'учебный план',
  fields: [
    { name: 'file_name', label: 'Имя файла', kind: 'text' },
    { name: 'group_name', label: 'Группа', kind: 'text' },
    { name: 'spec_code', label: 'Шифр профессии/специальности', kind: 'text' },
    { name: 'spec_name', label: 'Наименование профессии/специальности', kind: 'text' },
    {
      name: 'program_kind',
      label: 'Вид программы',
      kind: 'select',
      options: [
        { value: 'специальность', label: 'Специальность' },
        { value: 'профессия', label: 'Профессия' },
      ],
    },
    {
      name: 'ed_form',
      label: 'Форма обучения',
      kind: 'select',
      options: [
        { value: 'очная', label: 'Очная' },
        { value: 'заочная', label: 'Заочная' },
      ],
    },
    { name: 'year_begin', label: 'Год начала подготовки', kind: 'number' },
    { name: 'fgos_number', label: 'Номер ФГОС', kind: 'text' },
    { name: 'fgos_date', label: 'Дата ФГОС', kind: 'date' },
    { name: 'ratif_number', label: 'Номер протокола ЦМК', kind: 'text' },
    { name: 'ratif_date', label: 'Дата протокола ЦМК', kind: 'date' },
    { name: 'changed_at', label: 'Дата изменения', kind: 'datetime-local' },
  ],
  columns: [],
  schema: educationalPlanFormSchema,
  emptyValues: {
    file_name: '',
    group_name: '',
    spec_code: '',
    spec_name: '',
    document_type: 'спо',
    program_kind: 'специальность',
    ed_form: 'очная',
    year_begin: '',
    fgos_number: '',
    fgos_date: '',
    ratif_number: '',
    ratif_date: '',
    changed_at: '',
  },
  toFormValues: (row) => ({
    file_name: row?.file_name ?? '',
    group_name: row?.group_name ?? '',
    spec_code: row?.spec_code ?? '',
    spec_name: row?.spec_name ?? '',
    document_type: 'спо',
    program_kind: row?.program_kind === 'профессия' ? 'профессия' : 'специальность',
    ed_form: row?.ed_form === 'заочная' ? 'заочная' : 'очная',
    year_begin: row ? String(row.year_begin) : '',
    fgos_number: row?.fgos_number ?? '',
    fgos_date: row?.fgos_date ?? '',
    ratif_number: row?.ratif_number ?? '',
    ratif_date: row?.ratif_date ?? '',
    changed_at: row?.changed_at ? row.changed_at.slice(0, 16) : '',
  }),
  getRowId: (row) => row.id,
  getRowLabel: (row) => row.spec_name,
}
