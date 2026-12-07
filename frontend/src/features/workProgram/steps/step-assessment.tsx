import { useEffect, useState } from 'react'
import { AlertCircle, CheckCircle2, Plus, Trash2 } from 'lucide-react'
import type { AssessmentColumn, AssessmentSection } from '@/entities/workProgram/types'
import { Button } from '@/shared/ui/button'
import { Textarea } from '@/shared/ui/textarea'
import type { WorkProgramStepProps } from './types'

interface LocalRow {
  section: AssessmentSection
  column: AssessmentColumn
  text: string
}

const SECTIONS: Array<{ key: AssessmentSection; label: string }> = [
  { key: 'skills', label: 'Освоение умений, усваиваемых в ходе обучения' },
  { key: 'knowledge', label: 'Усвоение знаний, усваиваемых в ходе обучения' },
]

const COLUMNS: Array<{ key: AssessmentColumn; label: string }> = [
  { key: 'result', label: 'Результаты обучения' },
  { key: 'criteria', label: 'Критерии оценки' },
  { key: 'method', label: 'Методы оценки' },
]

/** Шаг 8: контроль и оценка с индикаторами заполненности по разделам. */
export function StepAssessment({ detail, save, reportErrors }: WorkProgramStepProps): JSX.Element {
  const [rows, setRows] = useState<LocalRow[]>(
    detail.assessment_rows.map((row) => ({
      section: row.section,
      column: row.column,
      text: row.text,
    })),
  )

  useEffect(() => {
    const errors: string[] = []
    for (const section of SECTIONS) {
      for (const column of COLUMNS) {
        const filled = rows.some(
          (row) => row.section === section.key && row.column === column.key && row.text.trim(),
        )
        if (!filled) {
          errors.push(`${section.label}: заполните «${column.label}»`)
        }
      }
    }
    reportErrors(errors)
  }, [rows, reportErrors])

  const persist = (next: LocalRow[]): void => {
    setRows(next)
    save({
      assessment_rows: next
        .filter((row) => row.text.trim())
        .map((row) => ({ section: row.section, column: row.column, text: row.text.trim() })),
    })
  }

  const rowsFor = (
    section: AssessmentSection,
    column: AssessmentColumn,
  ): Array<{ row: LocalRow; index: number }> =>
    rows
      .map((row, index) => ({ row, index }))
      .filter(({ row }) => row.section === section && row.column === column)

  const missingForSection = (section: AssessmentSection): string[] =>
    COLUMNS.filter(
      (column) =>
        !rows.some(
          (row) => row.section === section && row.column === column.key && row.text.trim(),
        ),
    ).map((column) => column.label)

  return (
    <div className="space-y-6">
      {SECTIONS.map((section) => {
        const missing = missingForSection(section.key)
        const complete = missing.length === 0
        const hint = complete ? 'Раздел заполнен' : `Необходимо заполнить: ${missing.join(', ')}`
        return (
          <div key={section.key} className="space-y-3">
            <div className="flex items-center gap-2">
              <h3 className="text-sm font-semibold">{section.label}:</h3>
              <span
                className={complete ? 'text-green-600' : 'text-amber-500'}
                title={hint}
                aria-label={hint}
              >
                {complete ? (
                  <CheckCircle2 className="h-4 w-4" />
                ) : (
                  <AlertCircle className="h-4 w-4" />
                )}
              </span>
            </div>
            <div className="grid gap-3 lg:grid-cols-3">
              {COLUMNS.map((column) => {
                const columnRows = rowsFor(section.key, column.key)
                const columnFilled = columnRows.some(({ row }) => row.text.trim())
                const columnHint = columnFilled
                  ? `Заполнено: ${column.label}`
                  : `Необходимо заполнить: ${column.label}`
                return (
                  <div key={column.key} className="space-y-2 rounded-md border p-3">
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-1.5">
                        <h4 className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                          {column.label}
                        </h4>
                        <span
                          className={columnFilled ? 'text-green-600' : 'text-amber-500'}
                          title={columnHint}
                          aria-label={columnHint}
                        >
                          {columnFilled ? (
                            <CheckCircle2 className="h-3.5 w-3.5" />
                          ) : (
                            <AlertCircle className="h-3.5 w-3.5" />
                          )}
                        </span>
                      </div>
                      <Button
                        type="button"
                        variant="ghost"
                        size="icon"
                        aria-label={`Добавить строку: ${column.label}`}
                        onClick={() =>
                          setRows((current) => [
                            ...current,
                            { section: section.key, column: column.key, text: '' },
                          ])
                        }
                      >
                        <Plus className="h-4 w-4" />
                      </Button>
                    </div>
                    {columnRows.length === 0 ? (
                      <p className="text-xs text-muted-foreground">Нажмите +, чтобы добавить</p>
                    ) : null}
                    <div className="space-y-2">
                      {columnRows.map(({ row, index }) => (
                        <div key={index} className="flex items-start gap-1">
                          <Textarea
                            value={row.text}
                            rows={2}
                            aria-label={`${column.label}: строка ${index + 1}`}
                            onChange={(event) =>
                              persist(
                                rows.map((item, rowIndex) =>
                                  rowIndex === index ? { ...item, text: event.target.value } : item,
                                ),
                              )
                            }
                          />
                          <Button
                            type="button"
                            variant="ghost"
                            size="icon"
                            aria-label="Удалить строку"
                            onClick={() =>
                              persist(rows.filter((_, rowIndex) => rowIndex !== index))
                            }
                          >
                            <Trash2 className="h-4 w-4" />
                          </Button>
                        </div>
                      ))}
                    </div>
                  </div>
                )
              })}
            </div>
          </div>
        )
      })}
    </div>
  )
}
