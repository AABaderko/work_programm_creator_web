import { useEffect, useMemo, useState } from 'react'
import { Plus, Trash2 } from 'lucide-react'
import type { CompetencyKind } from '@/entities/workProgram/types'
import { Badge } from '@/shared/ui/badge'
import { Button } from '@/shared/ui/button'
import { Textarea } from '@/shared/ui/textarea'
import type { WorkProgramStepProps } from './types'

interface LocalRow {
  competency_id: string
  kind: CompetencyKind
  text: string
}

function isLetterEdgeText(text: string): boolean {
  const value = text.trim()
  if (!value) return false
  // Скобки на краях формулировок разрешены, знаки препинания — нет.
  const isLetterOrParen = (char: string): boolean => /[A-Za-zА-Яа-яЁё()]/.test(char)
  return isLetterOrParen(value[0] ?? '') && isLetterOrParen(value[value.length - 1] ?? '')
}

/** Этап 3: умения и знания по каждой компетенции дисциплины. */
export function StepCompetencies({
  detail,
  save,
  reportErrors,
}: WorkProgramStepProps): JSX.Element {
  const [rows, setRows] = useState<LocalRow[]>(
    detail.competency_rows.map((row) => ({
      competency_id: row.competency_id,
      kind: row.kind,
      text: row.text,
    })),
  )
  const [selectedId, setSelectedId] = useState(detail.competencies[0]?.id ?? '')

  const selected = useMemo(
    () => detail.competencies.find((item) => item.id === selectedId) ?? null,
    [detail.competencies, selectedId],
  )

  const invalidRows = rows.filter((row) => row.text.trim() && !isLetterEdgeText(row.text))

  useEffect(() => {
    reportErrors(
      invalidRows.length > 0
        ? ['Строки умений и знаний должны начинаться и заканчиваться буквой']
        : [],
    )
  }, [invalidRows.length, reportErrors])

  const persist = (next: LocalRow[]): void => {
    setRows(next)
    save({
      competency_rows: next
        .filter((row) => row.text.trim() && isLetterEdgeText(row.text))
        .map((row) => ({
          competency_id: row.competency_id,
          kind: row.kind,
          text: row.text.trim(),
        })),
    })
  }

  const rowsFor = (kind: CompetencyKind): Array<{ row: LocalRow; index: number }> =>
    rows
      .map((row, index) => ({ row, index }))
      .filter(({ row }) => row.competency_id === selectedId && row.kind === kind)

  const addRow = (kind: CompetencyKind): void => {
    if (!selected) return
    setRows((current) => [...current, { competency_id: selected.id, kind, text: '' }])
  }

  const updateRow = (index: number, text: string): void => {
    const next = rows.map((row, rowIndex) => (rowIndex === index ? { ...row, text } : row))
    persist(next)
  }

  const removeRow = (index: number): void => {
    persist(rows.filter((_, rowIndex) => rowIndex !== index))
  }

  if (detail.competencies.length === 0) {
    return (
      <div className="rounded-md border border-dashed p-8 text-center text-sm text-muted-foreground">
        У дисциплины нет привязанных компетенций в учебном плане.
      </div>
    )
  }

  return (
    <div className="grid min-h-0 flex-1 gap-4 lg:grid-cols-[minmax(220px,320px)_1fr]">
      {/* Список кодов не расширяет сетку: он по высоте основной колонки
          и прокручивается, если компетенций слишком много. */}
      <div className="relative min-h-0 rounded-md border p-2">
        <div className="space-y-2 overflow-y-auto lg:absolute lg:inset-2">
          {detail.competencies.map((competency) => (
            <button
              key={competency.id}
              type="button"
              onClick={() => setSelectedId(competency.id)}
              className={`w-full rounded-md px-3 py-2 text-left text-sm transition-colors ${
                competency.id === selectedId
                  ? 'bg-primary text-primary-foreground'
                  : 'hover:bg-accent'
              }`}
            >
              <span className="font-semibold">{competency.index}</span>{' '}
              <span className="text-xs opacity-80">{competency.name}</span>
            </button>
          ))}
        </div>
      </div>

      <div className="space-y-4">
        {selected ? (
          <>
            <div className="flex items-center gap-2">
              <Badge>{selected.index}</Badge>
              <span className="text-sm text-muted-foreground">{selected.name}</span>
            </div>
            {(
              [
                ['skill', 'Умения'],
                ['knowledge', 'Знания'],
              ] as const
            ).map(([kind, label]) => (
              <div key={kind} className="space-y-2 rounded-md border p-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-semibold">{label}</h3>
                  <Button type="button" variant="outline" size="sm" onClick={() => addRow(kind)}>
                    <Plus className="h-4 w-4" />
                    Добавить строку
                  </Button>
                </div>
                {rowsFor(kind).length === 0 ? (
                  <p className="text-sm text-muted-foreground">
                    Строк пока нет. Нажмите «Добавить строку».
                  </p>
                ) : null}
                <div className="space-y-2">
                  {rowsFor(kind).map(({ row, index }) => {
                    const invalid = Boolean(row.text.trim()) && !isLetterEdgeText(row.text)
                    return (
                      <div key={`${kind}-${index}`} className="flex items-start gap-2">
                        <Textarea
                          value={row.text}
                          rows={2}
                          aria-label={`${label}: строка ${index + 1}`}
                          className={invalid ? 'border-destructive' : undefined}
                          placeholder="Начинается и заканчивается буквой"
                          onChange={(event) => updateRow(index, event.target.value)}
                        />
                        <Button
                          type="button"
                          variant="ghost"
                          size="icon"
                          aria-label="Удалить строку"
                          onClick={() => removeRow(index)}
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    )
                  })}
                </div>
              </div>
            ))}
            {invalidRows.length > 0 ? (
              <p className="text-sm text-destructive">
                Строка должна начинаться и заканчиваться буквой — уберите символы по краям.
              </p>
            ) : null}
          </>
        ) : null}
      </div>
    </div>
  )
}
