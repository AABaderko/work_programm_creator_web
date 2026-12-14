import { useEffect, useState, type MouseEvent } from 'react'
import { RefreshCw } from 'lucide-react'
import type { ResponsiblePerson, UpdateWorkProgramRequest } from '@/entities/workProgram/types'
import { Button } from '@/shared/ui/button'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'
import type { WorkProgramStepProps } from './types'

// Неизменяемое поле не должно ловить фокус: клик по нему игнорируется,
// и пользователь не путает его с редактируемыми полями.
const handleReadonlyMouseDown = (event: MouseEvent<HTMLInputElement>): void => {
  event.preventDefault()
}

/** Этап 1: сверка дисциплины, специальности и ответственных лиц. */
export function StepVerification({
  detail,
  save,
  reportErrors,
}: WorkProgramStepProps): JSX.Element {
  const [responsibleText, setResponsibleText] = useState<Record<string, string>>(() =>
    Object.fromEntries(detail.responsible.map((person) => [person.label, person.full_name ?? ''])),
  )

  useEffect(() => {
    const errors: string[] = []
    // Группа приходит из учебного плана и не редактируется на этом этапе.
    if (!(detail.group_name ?? '').trim()) errors.push('Укажите группу')
    reportErrors(errors)
  }, [detail.group_name, reportErrors])

  const responsiblePayload = (
    texts: Record<string, string>,
  ): UpdateWorkProgramRequest['responsible'] =>
    detail.responsible.map((person) => {
      const value = (texts[person.label] ?? '').trim()
      return { label: person.label, full_name: value ? value : null }
    })

  const handleResponsibleChange = (person: ResponsiblePerson, value: string): void => {
    const next = { ...responsibleText, [person.label]: value }
    setResponsibleText(next)
    save({ responsible: responsiblePayload(next) })
  }

  const handleResponsibleRefresh = (person: ResponsiblePerson): void => {
    const next = { ...responsibleText, [person.label]: person.linked_full_name ?? '' }
    setResponsibleText(next)
    save({ responsible: responsiblePayload(next) })
  }

  // Кнопка обновления нужна, если текст отличается от связанного значения:
  // пользователь правил вручную или справочник успел измениться. Протокол ЦМК
  // и приказ ФГОС не редактируются: они всегда берутся из учебного плана.
  const canRefresh = (person: ResponsiblePerson): boolean =>
    person.editable &&
    (responsibleText[person.label] ?? '').trim() !== (person.linked_full_name ?? '').trim()

  const isDoc = (label: string): boolean =>
    label.startsWith('Протокол') || label.startsWith('Приказ')
  const people = detail.responsible.filter((person) => !isDoc(person.label))
  const docs = detail.responsible.filter((person) => isDoc(person.label))

  const renderRow = (person: ResponsiblePerson): JSX.Element => (
    <div
      key={person.label}
      className="flex flex-col gap-1 px-4 py-2 text-sm sm:flex-row sm:items-center sm:justify-between sm:gap-4"
    >
      <span className="text-muted-foreground">{person.label}</span>
      <div className="flex items-center gap-2">
        {canRefresh(person) ? (
          <Button
            type="button"
            variant="ghost"
            size="icon"
            className="h-8 w-8 shrink-0"
            aria-label={`Обновить: ${person.label}`}
            title="Обновить из связанного источника"
            onClick={() => handleResponsibleRefresh(person)}
          >
            <RefreshCw className="h-4 w-4" />
          </Button>
        ) : null}
        {person.editable ? (
          <Input
            value={responsibleText[person.label] ?? ''}
            onChange={(event) => handleResponsibleChange(person, event.target.value)}
            placeholder={person.linked_full_name ?? 'Не указано'}
            aria-label={person.label}
            className="h-9 w-full text-right font-bold placeholder:font-normal sm:w-80"
          />
        ) : (
          <Input
            readOnly
            tabIndex={-1}
            onMouseDown={handleReadonlyMouseDown}
            value={person.full_name ?? ''}
            placeholder="Не указано"
            aria-label={person.label}
            className="h-9 w-full cursor-default bg-muted/40 text-right font-bold sm:w-80"
          />
        )}
      </div>
    </div>
  )

  return (
    <div className="space-y-6">
      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-md border p-4">
          <p className="text-xs uppercase tracking-wide text-muted-foreground">Дисциплина</p>
          <p className="mt-1 font-medium">
            {detail.discipline_index ? `${detail.discipline_index} ` : ''}
            {detail.discipline_name}
          </p>
        </div>
        <div className="rounded-md border p-4">
          <p className="text-xs uppercase tracking-wide text-muted-foreground">
            Специальность / профессия
          </p>
          <p className="mt-1 font-medium">
            {detail.spec_code} — {detail.spec_name}
          </p>
        </div>
        <div className="rounded-md border p-4">
          <p className="text-xs uppercase tracking-wide text-muted-foreground">Год начала</p>
          <p className="mt-1 font-medium">{detail.year_begin}</p>
        </div>
        <div className="rounded-md border p-4">
          <p className="text-xs uppercase tracking-wide text-muted-foreground">Автор</p>
          <p className="mt-1 font-medium">{detail.created_by_name ?? '—'}</p>
        </div>
      </div>

      <div className="space-y-2">
        <Label htmlFor="step-group">Группа</Label>
        {/* Группа берётся из учебного плана и на этом этапе не редактируется. */}
        <Input
          id="step-group"
          readOnly
          tabIndex={-1}
          onMouseDown={handleReadonlyMouseDown}
          value={detail.group_name ?? ''}
          placeholder="Не указано"
          className="cursor-default bg-muted/40 font-bold placeholder:font-normal"
        />
      </div>

      <div className="space-y-2">
        <h3 className="text-sm font-semibold">Ответственные лица</h3>
        <div className="divide-y rounded-md border">{people.map(renderRow)}</div>
        <p className="text-xs text-muted-foreground">
          Текст сохраняется в программе. Кнопка обновления возвращает значение из связанного
          справочника. Протокол ЦМК и приказ ФГОС берутся из учебного плана.
        </p>
      </div>

      {docs.length > 0 ? (
        <div className="space-y-2">
          <h3 className="text-sm font-semibold">Документы</h3>
          <div className="divide-y rounded-md border">{docs.map(renderRow)}</div>
        </div>
      ) : null}
    </div>
  )
}
