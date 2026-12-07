import { useEffect, useMemo } from 'react'
import type { AttestationType, WorkProgramHours } from '@/entities/workProgram/types'
import { Label } from '@/shared/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/shared/ui/select'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/shared/ui/table'
import type { WorkProgramStepProps } from './types'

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
      errors.push('Выберите тип промежуточной аттестации для курсового проекта')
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
            {rows.map((row) =>
              row.key === 'attestation' ? (
                <TableRow key={row.key} className="border-2 border-foreground">
                  <TableCell className="font-semibold">{row.label}</TableCell>
                  <TableCell className="font-semibold">{row.hours}</TableCell>
                </TableRow>
              ) : (
                <TableRow key={row.key}>
                  <TableCell>{row.label}</TableCell>
                  <TableCell>{row.hours}</TableCell>
                </TableRow>
              ),
            )}
          </TableBody>
        </Table>
      </div>

      {needsAttestationType ? (
        <div className="max-w-sm space-y-2">
          <Label htmlFor="attestation-type">
            Тип промежуточной аттестации по курсовому проекту
          </Label>
          <Select
            value={hours.attestation_type ?? '__none__'}
            onValueChange={updateAttestationType}
            disabled={hours.attestation_type_locked}
          >
            <SelectTrigger id="attestation-type">
              <SelectValue placeholder="Выберите тип" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="__none__">Не выбрано</SelectItem>
              <SelectItem value="проект">Проект</SelectItem>
              <SelectItem value="работа">Работа</SelectItem>
            </SelectContent>
          </Select>
          <p className="text-xs text-muted-foreground">
            {hours.attestation_type_locked
              ? 'Тип задан учебным планом и не редактируется.'
              : 'В учебном плане тип не указан — выберите его вручную.'}
          </p>
        </div>
      ) : null}
    </div>
  )
}
