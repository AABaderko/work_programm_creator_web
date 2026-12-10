import { useEffect, useMemo } from 'react'
import type { AttestationType, HoursRow, WorkProgramHours } from '@/entities/workProgram/types'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/shared/ui/select'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/shared/ui/table'
import type { WorkProgramStepProps } from './types'

/** Ненавязчивый знак часов, перенесенных в диф зачет (не рамка). */
function MovedHoursMark({ sources }: { sources: string[] }): JSX.Element {
  const from = sources.length > 0 ? sources.join(', ') : 'занятий'
  return (
    <span
      className="cursor-help align-super text-[10px] font-bold text-muted-foreground"
      title={`Часы перенесены из ${from} в счет дифференцированного зачета`}
    >
      *
    </span>
  )
}

/** Порядок строк «Объема часов»: аттестация всегда последняя. */
const HOUR_ROW_ORDER = [
  'theory',
  'practice',
  'lab',
  'course_project',
  'consultations',
  'self_study',
  'attestation',
] as const

/** Варианты строки курсового проектирования: сама строка и есть поле выбора. */
const COURSE_PROJECT_OPTIONS: Array<{ value: string; label: string }> = [
  { value: '__none__', label: 'Курсовое проектирование' },
  { value: 'проект', label: 'Курсовой проект' },
  { value: 'работа', label: 'Курсовая работа' },
]

function sortRows(hours: WorkProgramHours): WorkProgramHours['rows'] {
  const rank = (key: string): number => {
    const index = HOUR_ROW_ORDER.indexOf(key as (typeof HOUR_ROW_ORDER)[number])
    return index === -1 ? HOUR_ROW_ORDER.length : index
  }
  return [...hours.rows].sort((left, right) => rank(left.key) - rank(right.key))
}

/** Шаг 4: объем часов (только просмотр, рассчитывается из учебного плана). */
export function StepHours({ detail, save, reportErrors }: WorkProgramStepProps): JSX.Element {
  const hours = detail.hours
  const rows = useMemo(() => sortRows(hours), [hours])

  const practiceTotal = useMemo(
    () =>
      rows
        .filter((row) => hours.practical_components.includes(row.key))
        .reduce((sum, row) => sum + (Number.isFinite(row.hours) ? row.hours : 0), 0),
    [rows, hours.practical_components],
  )

  const courseProject = rows.find((row) => row.key === 'course_project')
  const needsAttestationType = Boolean(courseProject && courseProject.hours > 0)
  // Аттестация разбивается по типам из учебного плана:
  // «Промежуточная аттестация (Экзамен)», «Промежуточная аттестация (Зачет)» и т.д.
  const attestationRows = useMemo(
    () => (hours.attestation_rows.length > 0 ? hours.attestation_rows : null),
    [hours.attestation_rows],
  )
  // Источники, из которых часы перенесены в диф зачет (для знака и подсказки).
  const movedSources = useMemo(() => {
    const sources = new Set<string>()
    for (const row of attestationRows ?? rows) {
      if (row.hours > 0) {
        for (const source of row.moved_from ?? []) {
          sources.add(source)
        }
      }
    }
    return Array.from(sources)
  }, [attestationRows, rows])

  useEffect(() => {
    const errors: string[] = []
    if (hours.total_max <= 0) {
      errors.push('Максимальное количество часов должно быть больше нуля')
    }
    if (detail.discipline_total_hours > 0 && hours.total_max > detail.discipline_total_hours) {
      errors.push(
        `Объем по дисциплине ${detail.discipline_total_hours} ч, указано ${hours.total_max} ч`,
      )
    }
    if (practiceTotal > hours.total_max) {
      errors.push('Практическая подготовка не может превышать общий объем часов')
    }
    if (needsAttestationType && !hours.attestation_type) {
      errors.push(
        'Укажите вид работы для курсового проектирования: курсовой проект или курсовая работа',
      )
    }
    reportErrors(errors)
  }, [
    detail.discipline_total_hours,
    hours.attestation_type,
    hours.total_max,
    needsAttestationType,
    practiceTotal,
    reportErrors,
  ])

  const updateAttestationType = (value: string): void => {
    save({
      hours: {
        ...hours,
        attestation_type: value === '__none__' ? null : (value as AttestationType),
      },
    })
  }

  return (
    <div className="space-y-6">
      <div className="space-y-2">
        <h3 className="text-sm font-semibold">Объем часов</h3>
        <p className="text-xs text-muted-foreground">
          Объем часов рассчитывается из учебного плана и недоступен для редактирования. В рабочую
          программу попадают строки с ненулевым значением.
          {hours.mandatory_diff_credits
            ? ' Переключатель «Обязательные дифференцированные зачеты» включен в учебном плане: при не указанных часах аттестации последняя лекция идет в счет дифференцированного зачета.'
            : ''}
        </p>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Вид учебной работы</TableHead>
              <TableHead className="w-40">Объем в часах</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            <TableRow>
              <TableCell className="font-medium">
                Объем образовательной программы учебной дисциплины
              </TableCell>
              <TableCell>{hours.total_max}</TableCell>
            </TableRow>
            <TableRow>
              <TableCell className="font-medium">
                В том числе в форме практической подготовки
              </TableCell>
              <TableCell>{practiceTotal}</TableCell>
            </TableRow>
            <TableRow>
              <TableCell className="font-medium text-muted-foreground">в т.ч.:</TableCell>
              <TableCell />
            </TableRow>
            {rows.map((row) => {
              if (row.key === 'course_project') {
                // Курсовой проект и курсовая работа не относятся к часам промежуточной
                // аттестации: строка сама отображает вид работы и часы, вид можно выбрать.
                return (
                  <TableRow key={row.key}>
                    <TableCell className="font-semibold">
                      <Select
                        value={hours.attestation_type ?? '__none__'}
                        onValueChange={updateAttestationType}
                        disabled={hours.attestation_type_locked}
                      >
                        <SelectTrigger
                          aria-label="Вид работы по курсовому проектированию"
                          className="h-8 w-fit min-w-56 border-0 bg-transparent px-2 font-semibold shadow-none focus:ring-0 data-[state=open]:bg-accent"
                        >
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent>
                          {COURSE_PROJECT_OPTIONS.map((option) => (
                            <SelectItem key={option.value} value={option.value}>
                              {option.label}
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </TableCell>
                    <TableCell className="font-semibold">{row.hours}</TableCell>
                  </TableRow>
                )
              }
              if (row.key === 'attestation') {
                const renderAttestationRow = (attestationRow: HoursRow): JSX.Element => (
                  <TableRow key={attestationRow.key}>
                    <TableCell className="font-semibold">
                      {attestationRow.label}
                      {(attestationRow.moved_from?.length ?? 0) > 0 ? (
                        <MovedHoursMark sources={attestationRow.moved_from ?? []} />
                      ) : null}
                    </TableCell>
                    <TableCell className="font-semibold">{attestationRow.hours}</TableCell>
                  </TableRow>
                )
                if (attestationRows) {
                  return attestationRows.map(renderAttestationRow)
                }
                return renderAttestationRow(row)
              }
              return (
                <TableRow key={row.key}>
                  <TableCell>{row.label}</TableCell>
                  <TableCell>{row.hours}</TableCell>
                </TableRow>
              )
            })}
          </TableBody>
        </Table>
        {movedSources.length > 0 ? (
          <p className="text-xs text-muted-foreground">
            <span className="font-semibold" aria-hidden="true">
              *
            </span>{' '}
            Часы перенесены из {movedSources.join(', ')} в счет дифференцированного зачета (когда
            часы аттестации не указаны в учебном плане).
          </p>
        ) : null}
      </div>

      {needsAttestationType ? (
        <p className="text-xs text-muted-foreground" id="attestation-type-hint">
          {hours.attestation_type_locked
            ? 'Вид задан учебным планом и не редактируется.'
            : 'В учебном плане вид не указан — выберите его в строке «Курсовое проектирование» таблицы выше.'}
        </p>
      ) : null}
    </div>
  )
}
